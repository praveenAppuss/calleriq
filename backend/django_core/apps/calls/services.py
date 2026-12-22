"""Call event ingestion, least-privilege screen-pop building, and real-time dispatch."""

from __future__ import annotations

import logging
from datetime import datetime

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.common.services import normalize_phone_number
from apps.leads.models import Lead
from apps.leads.services import lookup_lead_by_phone

from .models import CallDirection, CallEvent, CallLog, CallStatus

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
    """Mask middle digits for unauthorized caller identification views."""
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
    """Build a least-privilege caller screen-pop payload.

    - Unknown caller: `caller_type = "NEW_CALLER"`, no CRM fields leaked.
    - Authorized viewer (ADMIN, MANAGER, or assigned SALES_REP): full caller card + lead link.
    - Different SALES_REP: minimal masked identification only (NO notes, NO email, NO lead URL).
    """
    if lead is None:
        return {
            "caller_type": "NEW_CALLER",
            "matched": False,
            "can_view_lead": False,
            "lead_id": None,
            "caller_name": "Unknown Caller",
            "phone_number": normalized_phone,
            "location": "",
            "pipeline_name": None,
            "pipeline_source": None,
            "lead_status": None,
            "assigned_rep_name": None,
            "recent_call_summary": None,
            "call": _serialize_call_summary(call_log) if call_log else None,
        }

    is_authorized = for_supervisor or (
        viewer is not None
        and (
            viewer.role in {UserRole.ADMIN, UserRole.MANAGER}
            or lead.assigned_to_id == viewer.id
        )
    )

    recent_summary = None
    if is_authorized:
        last_call = (
            CallLog.objects.filter(lead=lead)
            .exclude(pk=call_log.pk if call_log else None)
            .order_by("-started_at")
            .first()
        )
        if last_call:
            recent_summary = (
                f"{last_call.direction} {last_call.status}"
                + (f" ({last_call.duration_seconds}s)" if last_call.duration_seconds else "")
            )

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
        "call": _serialize_call_summary(call_log) if call_log else None,
    }


def _serialize_call_summary(call_log: CallLog) -> dict:
    return {
        "id": str(call_log.id),
        "provider": call_log.provider,
        "provider_call_id": call_log.provider_call_id,
        "direction": call_log.direction,
        "status": call_log.status,
        "started_at": call_log.started_at.isoformat(),
        "answered_at": call_log.answered_at.isoformat() if call_log.answered_at else None,
        "ended_at": call_log.ended_at.isoformat() if call_log.ended_at else None,
        "duration_seconds": call_log.duration_seconds,
    }


def _broadcast_screen_pop(
    *,
    normalized_phone: str,
    lead: Lead | None,
    call_log: CallLog,
    event_type: str,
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
        # Admins and Managers receive full authorized event in crm_supervisors group.
        async_to_sync(channel_layer.group_send)("crm_supervisors", supervisor_payload)

        # Representative receives scoped payload ONLY for their own channel group.
        target_rep = call_log.representative
        if target_rep is not None:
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
    """Persist, deduplicate, identify caller, log activity, and broadcast a call event."""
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

    # External phone is caller for inbound calls, recipient for outbound calls.
    external_raw = (
        payload["from_number"]
        if direction == CallDirection.INBOUND
        else payload["to_number"]
    )
    normalized_phone, lead = lookup_lead_by_phone(external_raw)

    # Resolve target representative from email if provided, else fallback to lead owner.
    representative = None
    rep_email = (payload.get("representative_email") or "").strip().lower()
    if rep_email:
        representative = User.objects.filter(email=rep_email, is_active=True).first()
    if representative is None and lead is not None and lead.assigned_to_id:
        representative = lead.assigned_to

    new_status = EVENT_TYPE_TO_STATUS.get(event_type, CallStatus.RINGING)

    # Fast deduplication check before entering write transaction.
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
        call_log, created = CallLog.objects.get_or_create(
            provider=provider,
            provider_call_id=provider_call_id,
            defaults={
                "lead": lead,
                "phone_number": normalized_phone,
                "representative": representative,
                "direction": direction,
                "status": new_status,
                "started_at": occurred_at,
                "answered_at": occurred_at if new_status == CallStatus.ANSWERED else None,
                "ended_at": occurred_at if new_status in {CallStatus.COMPLETED, CallStatus.FAILED} else None,
                "duration_seconds": duration_seconds,
                "metadata": metadata,
            },
        )
        if not created:
            # Prevent terminal call states from reverting back to RINGING/ANSWERED.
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
            if representative and call_log.representative_id is None:
                call_log.representative = representative
            if new_status == CallStatus.ANSWERED and call_log.answered_at is None:
                call_log.answered_at = occurred_at
            if new_status in {CallStatus.COMPLETED, CallStatus.FAILED, CallStatus.REJECTED}:
                call_log.ended_at = occurred_at
            if duration_seconds is not None:
                call_log.duration_seconds = duration_seconds
            if metadata:
                merged = dict(call_log.metadata or {})
                merged.update(metadata)
                call_log.metadata = merged
            call_log.save()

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

        # Record a single non-duplicate CALL activity on terminal lifecycle events.
        if lead is not None and new_status in {CallStatus.COMPLETED, CallStatus.FAILED, CallStatus.MISSED, CallStatus.REJECTED}:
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
                    performed_by=representative,
                )

    _broadcast_screen_pop(
        normalized_phone=normalized_phone,
        lead=lead,
        call_log=call_log,
        event_type=event_type,
    )

    return {
        "duplicate": False,
        "provider_event_id": provider_event_id,
        "call_log_id": str(call_log.id),
        "call_status": call_log.status,
        "caller_type": "KNOWN_LEAD" if lead else "NEW_CALLER",
        "normalized_phone_number": normalized_phone,
        "representative_id": str(representative.id) if representative else None,
    }
