"""Call event ingestion, DB-driven caller ID, smart routing, and real-time dispatch."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.leads.models import Lead
from apps.leads.services import lookup_lead_by_phone

from .models import CallDirection, CallEvent, CallLog, CallStatus
from .routing import (
    get_routing_timeout_seconds,
    resolve_initial_targets,
    schedule_escalation_check,
)

logger = logging.getLogger(__name__)

EVENT_TYPE_TO_STATUS = {
    "incoming_call": CallStatus.RINGING,
    "outgoing_call": CallStatus.RINGING,
    "call_answered": CallStatus.ANSWERED,
    "call_completed": CallStatus.COMPLETED,
    "call_rejected": CallStatus.REJECTED,
    "call_failed": CallStatus.FAILED,
}

TERMINAL_STATUSES = {
    CallStatus.COMPLETED,
    CallStatus.REJECTED,
    CallStatus.MISSED,
    CallStatus.FAILED,
    CallStatus.BUSY,
    CallStatus.CANCELLED,
}


def mask_phone_number(normalized_phone: str) -> str:
    if not normalized_phone or len(normalized_phone) <= 6:
        return "***"
    return f"{normalized_phone[:4]}{'*' * (len(normalized_phone) - 7)}{normalized_phone[-3:]}"


def build_screen_pop_payload(
    *,
    normalized_phone: str,
    lead: Lead | None,
    call_log: CallLog | None = None,
    viewer: User | None = None,
    for_supervisor: bool = False,
) -> dict:
    """Build a least-privilege caller screen-pop payload backed by real PostgreSQL history."""
    if lead is None:
        return {
            "caller_type": "NEW_CALLER",
            "matched": False,
            "can_view_lead": False,
            "lead_id": None,
            "caller_name": "Unknown Caller",
            "phone_number": normalized_phone,
            "email": None,
            "notes": None,
            "location": "",
            "pipeline_name": None,
            "pipeline_source": None,
            "lead_status": None,
            "assigned_rep_name": None,
            "recent_call_summary": None,
            "incoming_call_count": 0,
            "outgoing_call_count": 0,
            "previous_handlers": [],
            "previous_incoming_handlers": [],
            "previous_outgoing_handlers": [],
            "recent_activities": [],
            "call": _serialize_call_summary(call_log) if call_log else None,
        }

    is_authorized = for_supervisor or (
        viewer is not None
        and (
            viewer.role in {UserRole.ADMIN, UserRole.MANAGER}
            or lead.assigned_to_id == viewer.id
        )
    )

    incoming_count = 0
    outgoing_count = 0
    previous_handlers: list[str] = []
    previous_incoming_handlers: list[str] = []
    previous_outgoing_handlers: list[str] = []
    recent_activities: list[dict] = []
    recent_summary = None

    if is_authorized:
        prior_qs = CallLog.objects.filter(lead=lead, is_demo=lead.is_demo).select_related(
            "handled_by", "representative"
        )
        if call_log is not None:
            prior_qs = prior_qs.exclude(pk=call_log.pk)

        incoming_count = prior_qs.filter(direction=CallDirection.INBOUND).count()
        outgoing_count = prior_qs.filter(direction=CallDirection.OUTBOUND).count()

        last_call = prior_qs.order_by("-started_at").first()
        if last_call:
            recent_summary = (
                f"{last_call.direction} {last_call.status}"
                + (f" ({last_call.duration_seconds}s)" if last_call.duration_seconds is not None else "")
            )

        seen_all: set[str] = set()
        seen_in: set[str] = set()
        seen_out: set[str] = set()
        for c in prior_qs.order_by("-started_at")[:30]:
            rep_obj = c.handled_by or c.representative
            if not rep_obj:
                continue
            name = rep_obj.full_name
            if name not in seen_all:
                seen_all.add(name)
                previous_handlers.append(name)
            if c.direction == CallDirection.INBOUND and name not in seen_in:
                seen_in.add(name)
                previous_incoming_handlers.append(name)
            elif c.direction == CallDirection.OUTBOUND and name not in seen_out:
                seen_out.add(name)
                previous_outgoing_handlers.append(name)

        recent_activities = [
            {
                "id": str(act.id),
                "activity_type": act.activity_type,
                "description": act.description,
                "performed_by_name": act.performed_by.full_name if act.performed_by else None,
                "created_at": act.created_at.isoformat(),
            }
            for act in LeadActivity.objects.filter(lead=lead)
            .select_related("performed_by")
            .order_by("-created_at")[:5]
        ]

    return {
        "caller_type": "KNOWN_LEAD",
        "matched": True,
        "can_view_lead": is_authorized,
        "lead_id": str(lead.id) if is_authorized else None,
        "caller_name": lead.full_name,
        "phone_number": normalized_phone if is_authorized else mask_phone_number(normalized_phone),
        "email": lead.email if is_authorized else None,
        "notes": lead.notes if is_authorized else None,
        "location": lead.location,
        "pipeline_name": lead.pipeline.name if lead.pipeline else None,
        "pipeline_source": lead.pipeline.source_type if lead.pipeline else None,
        "lead_status": lead.status if is_authorized else None,
        "assigned_rep_name": lead.assigned_to.full_name if lead.assigned_to else "Unassigned",
        "recent_call_summary": recent_summary,
        "incoming_call_count": incoming_count,
        "outgoing_call_count": outgoing_count,
        "previous_handlers": previous_handlers,
        "previous_incoming_handlers": previous_incoming_handlers,
        "previous_outgoing_handlers": previous_outgoing_handlers,
        "recent_activities": recent_activities,
        "call": _serialize_call_summary(call_log) if call_log else None,
    }


def _serialize_call_summary(call_log: CallLog) -> dict:
    return {
        "id": str(call_log.id),
        "provider": call_log.provider,
        "provider_call_id": call_log.provider_call_id,
        "direction": call_log.direction,
        "status": call_log.status,
        "routing_stage": call_log.routing_stage,
        "routing_timeout_seconds": call_log.routing_timeout_seconds,
        "offered_to_ids": call_log.offered_to_ids or [],
        "handled_by_id": str(call_log.handled_by_id) if call_log.handled_by_id else None,
        "handled_by_name": call_log.handled_by.full_name if call_log.handled_by_id else None,
        "started_at": call_log.started_at.isoformat(),
        "answered_at": call_log.answered_at.isoformat() if call_log.answered_at else None,
        "ended_at": call_log.ended_at.isoformat() if call_log.ended_at else None,
        "duration_seconds": call_log.duration_seconds,
    }


def broadcast_call_to_users(
    *,
    normalized_phone: str,
    lead: Lead | None,
    call_log: CallLog,
    event_type: str,
    target_users: list[User],
) -> None:
    """Send scoped real-time screen-pop messages via Redis Channels."""
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return

    supervisor_payload = {
        "type": "call.event",
        "event_type": event_type,
        "screen_pop": build_screen_pop_payload(
            normalized_phone=normalized_phone,
            lead=lead,
            call_log=call_log,
            for_supervisor=True,
        ),
    }

    try:
        async_to_sync(channel_layer.group_send)("crm_supervisors", supervisor_payload)
        for target_rep in target_users:
            rep_payload = {
                "type": "call.event",
                "event_type": event_type,
                "screen_pop": build_screen_pop_payload(
                    normalized_phone=normalized_phone,
                    lead=lead,
                    call_log=call_log,
                    viewer=target_rep,
                ),
            }
            async_to_sync(channel_layer.group_send)(
                f"rep_{target_rep.id}", rep_payload
            )
    except Exception:
        logger.exception("screen_pop_broadcast_failed call_id=%s", call_log.provider_call_id)


def ingest_normalized_call_event(payload: dict) -> dict:
    """Persist, deduplicate, identify caller from PostgreSQL, smart-route, and broadcast."""
    provider = payload["provider"].strip().lower()
    provider_event_id = payload["provider_event_id"].strip()
    provider_call_id = payload["provider_call_id"].strip()
    event_type = payload["event_type"]
    raw_direction = payload["direction"].upper()
    direction = (
        CallDirection.INBOUND
        if raw_direction == "INBOUND"
        else CallDirection.OUTBOUND
    )
    occurred_at: datetime = payload.get("occurred_at") or timezone.now()
    duration_seconds = payload.get("duration_seconds")
    metadata = payload.get("metadata") or {}

    external_raw = (
        payload["from_number"]
        if direction == CallDirection.INBOUND
        else payload["to_number"]
    )
    normalized_phone, lead = lookup_lead_by_phone(external_raw)

    preferred_rep = None
    rep_email = (payload.get("representative_email") or "").strip().lower()
    if rep_email:
        preferred_rep = User.objects.filter(email=rep_email, is_active=True).first()

    # Smart routing: Priority 1 assigned available rep; Priority 2 fallback available reps.
    routing_stage = "PRIMARY"
    target_reps: list[User] = []
    if direction == CallDirection.INBOUND and event_type == "incoming_call":
        routing_stage, target_reps = resolve_initial_targets(lead=lead, preferred_rep=preferred_rep)
    elif preferred_rep is not None:
        target_reps = [preferred_rep]
    elif lead is not None and lead.assigned_to_id:
        target_reps = [lead.assigned_to]

    offered_ids = [str(r.id) for r in target_reps]
    primary_rep = target_reps[0] if len(target_reps) == 1 else (
        lead.assigned_to if lead and lead.assigned_to_id else preferred_rep
    )
    new_status = EVENT_TYPE_TO_STATUS.get(event_type, CallStatus.RINGING)
    is_demo_call = provider in {"mock", "demo"}

    existing_event = CallEvent.objects.select_related("call_log").filter(
        provider=provider, provider_event_id=provider_event_id
    ).first()
    if existing_event is not None:
        return {
            "duplicate": True,
            "provider_event_id": provider_event_id,
            "call_log_id": str(existing_event.call_log_id),
            "call_status": existing_event.call_log.status,
            "caller_type": "KNOWN_LEAD" if existing_event.call_log.lead_id else "NEW_CALLER",
            "normalized_phone_number": existing_event.call_log.normalized_phone_number,
        }

    with transaction.atomic():
        timeout_seconds = get_routing_timeout_seconds()
        due_at = (
            occurred_at + timedelta(seconds=timeout_seconds)
            if direction == CallDirection.INBOUND and new_status == CallStatus.RINGING
            else None
        )
        call_log, created = CallLog.objects.get_or_create(
            provider=provider,
            provider_call_id=provider_call_id,
            defaults={
                "lead": lead,
                "phone_number": normalized_phone,
                "representative": primary_rep,
                "routing_stage": routing_stage,
                "offered_to_ids": offered_ids,
                "routing_timeout_seconds": timeout_seconds,
                "escalation_due_at": due_at,
                "direction": direction,
                "status": new_status,
                "started_at": occurred_at,
                "answered_at": occurred_at if new_status == CallStatus.ANSWERED else None,
                "ended_at": occurred_at if new_status in {CallStatus.COMPLETED, CallStatus.FAILED, CallStatus.REJECTED} else None,
                "duration_seconds": duration_seconds,
                "is_demo": is_demo_call,
                "metadata": metadata,
            },
        )
        if not created:
            if call_log.status in TERMINAL_STATUSES and new_status not in TERMINAL_STATUSES:
                return {
                    "duplicate": False,
                    "ignored_transition": True,
                    "provider_event_id": provider_event_id,
                    "call_log_id": str(call_log.id),
                    "call_status": call_log.status,
                    "caller_type": "KNOWN_LEAD" if call_log.lead_id else "NEW_CALLER",
                    "normalized_phone_number": call_log.normalized_phone_number,
                }
            call_log.status = new_status
            if lead and call_log.lead_id is None:
                call_log.lead = lead
            if primary_rep and call_log.representative_id is None:
                call_log.representative = primary_rep
            if new_status == CallStatus.ANSWERED:
                if call_log.answered_at is None:
                    call_log.answered_at = occurred_at
                if preferred_rep and call_log.handled_by_id is None:
                    call_log.handled_by = preferred_rep
            if new_status in {CallStatus.COMPLETED, CallStatus.FAILED, CallStatus.REJECTED}:
                call_log.ended_at = occurred_at
            if duration_seconds is not None:
                call_log.duration_seconds = duration_seconds
            if metadata:
                merged = dict(call_log.metadata or {})
                merged.update(metadata)
                call_log.metadata = merged
            call_log.save()
            # On updates, notify whoever was offered / handles the call.
            if not target_reps and call_log.offered_to_ids:
                target_reps = list(User.objects.filter(id__in=call_log.offered_to_ids))

        try:
            CallEvent.objects.create(
                call_log=call_log,
                provider=provider,
                provider_event_id=provider_event_id,
                event_type=event_type,
                occurred_at=occurred_at,
                payload={"event_type": event_type, "duration_seconds": duration_seconds},
            )
        except IntegrityError:
            return {
                "duplicate": True,
                "provider_event_id": provider_event_id,
                "call_log_id": str(call_log.id),
                "call_status": call_log.status,
                "caller_type": "KNOWN_LEAD" if call_log.lead_id else "NEW_CALLER",
                "normalized_phone_number": call_log.normalized_phone_number,
            }

        if lead is not None and new_status in {
            CallStatus.COMPLETED,
            CallStatus.FAILED,
            CallStatus.MISSED,
            CallStatus.REJECTED,
        }:
            marker = f"[call:{provider}:{provider_call_id}:{new_status}]"
            if not LeadActivity.objects.filter(
                lead=lead, activity_type=ActivityType.CALL, description__contains=marker
            ).exists():
                duration_label = (
                    f" ({duration_seconds}s)" if duration_seconds is not None else ""
                )
                LeadActivity.objects.create(
                    lead=lead,
                    activity_type=ActivityType.CALL,
                    description=(
                        f"{call_log.direction} call {new_status}{duration_label} "
                        f"via {provider} {marker}"
                    ),
                    performed_by=call_log.handled_by or call_log.representative,
                )

    broadcast_call_to_users(
        normalized_phone=normalized_phone,
        lead=lead,
        call_log=call_log,
        event_type=event_type,
        target_users=target_reps,
    )

    if created and call_log.escalation_due_at is not None:
        schedule_escalation_check(
            call_id=call_log.id,
            delay_seconds=call_log.routing_timeout_seconds,
        )

    return {
        "duplicate": False,
        "provider_event_id": provider_event_id,
        "call_log_id": str(call_log.id),
        "call_status": call_log.status,
        "routing_stage": call_log.routing_stage,
        "offered_to_ids": call_log.offered_to_ids,
        "caller_type": "KNOWN_LEAD" if lead else "NEW_CALLER",
        "normalized_phone_number": normalized_phone,
        "representative_id": str(call_log.representative_id) if call_log.representative_id else None,
    }
