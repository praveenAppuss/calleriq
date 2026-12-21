"""Service layer encapsulating Lead domain logic, audit activities, and phone lookup."""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.common.services import normalize_phone_number

from .models import Lead


def lookup_lead_by_phone(raw_phone: str) -> tuple[str, Lead | None]:
    """Normalize an international phone number and perform an indexed Lead lookup.

    Uses `select_related` to prevent N+1 queries and filters out archived leads.
    Raises Django ValidationError if the phone number is invalid.
    """
    normalized = normalize_phone_number(raw_phone)
    lead = (
        Lead.objects.select_related("pipeline", "assigned_to")
        .filter(normalized_phone_number=normalized, is_archived=False)
        .first()
    )
    return normalized, lead


@transaction.atomic
def create_lead_with_activity(*, validated_data: dict, actor: User) -> Lead:
    """Create a Lead and record its initial creation activity atomically."""
    if actor.role == UserRole.SALES_REP and not validated_data.get("assigned_to"):
        validated_data["assigned_to"] = actor

    lead = Lead.objects.create(**validated_data)

    LeadActivity.objects.create(
        lead=lead,
        activity_type=ActivityType.NOTE,
        description=f"Lead created in pipeline '{lead.pipeline.name}'.",
        performed_by=actor,
    )
    if lead.assigned_to:
        LeadActivity.objects.create(
            lead=lead,
            activity_type=ActivityType.ASSIGNMENT,
            description=f"Assigned to {lead.assigned_to.full_name}.",
            performed_by=actor,
        )
    return lead


@transaction.atomic
def update_lead_with_activity(
    *, lead: Lead, validated_data: dict, actor: User
) -> Lead:
    """Update a Lead and automatically emit accurate, non-duplicate audit activities."""
    old_status = lead.status
    old_pipeline = lead.pipeline
    old_assignee = lead.assigned_to

    for field, value in validated_data.items():
        setattr(lead, field, value)
    lead.save()

    if lead.status != old_status:
        LeadActivity.objects.create(
            lead=lead,
            activity_type=ActivityType.STATUS_CHANGE,
            description=f"Status changed from {old_status} to {lead.status}.",
            performed_by=actor,
        )

    if lead.pipeline_id != old_pipeline.id:
        LeadActivity.objects.create(
            lead=lead,
            activity_type=ActivityType.PIPELINE_UPDATE,
            description=f"Pipeline changed from '{old_pipeline.name}' to '{lead.pipeline.name}'.",
            performed_by=actor,
        )

    if lead.assigned_to_id != (old_assignee.id if old_assignee else None):
        prev_label = old_assignee.full_name if old_assignee else "Unassigned"
        new_label = lead.assigned_to.full_name if lead.assigned_to else "Unassigned"
        LeadActivity.objects.create(
            lead=lead,
            activity_type=ActivityType.ASSIGNMENT,
            description=f"Assigned representative changed from {prev_label} to {new_label}.",
            performed_by=actor,
        )

    return lead


@transaction.atomic
def assign_lead(*, lead: Lead, representative: User | None, actor: User) -> Lead:
    """Assign or unassign a lead and record an explicit ASSIGNMENT activity."""
    old_assignee = lead.assigned_to
    new_id = representative.id if representative else None
    old_id = old_assignee.id if old_assignee else None

    if old_id == new_id:
        return lead

    lead.assigned_to = representative
    lead.save(update_fields=["assigned_to", "updated_at"])

    prev_label = old_assignee.full_name if old_assignee else "Unassigned"
    new_label = representative.full_name if representative else "Unassigned"
    LeadActivity.objects.create(
        lead=lead,
        activity_type=ActivityType.ASSIGNMENT,
        description=f"Assigned representative changed from {prev_label} to {new_label}.",
        performed_by=actor,
    )
    return lead


@transaction.atomic
def archive_lead(*, lead: Lead, actor: User) -> Lead:
    """Soft-delete (archive) a lead so call history and activity timelines stay intact."""
    if not lead.is_archived:
        lead.is_archived = True
        lead.archived_at = timezone.now()
        lead.save(update_fields=["is_archived", "archived_at", "updated_at"])
        LeadActivity.objects.create(
            lead=lead,
            activity_type=ActivityType.NOTE,
            description="Lead archived (historical records preserved).",
            performed_by=actor,
        )
    return lead
