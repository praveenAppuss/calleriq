"""Smart incoming call routing, server-side availability checks, and atomic first-accept-wins."""

from __future__ import annotations

import logging
import threading
from datetime import timedelta

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.leads.models import Lead

from .models import CallDirection, CallLog, CallStatus

logger = logging.getLogger(__name__)


def get_routing_timeout_seconds() -> int:
    return int(getattr(settings, "CALL_ROUTING_TIMEOUT_SECONDS", 15))


def is_rep_busy(user_id) -> bool:
    """True when the representative currently has an active ANSWERED call."""
    return CallLog.objects.filter(
        handled_by_id=user_id,
        status=CallStatus.ANSWERED,
    ).exists()


def is_rep_eligible(user: User | None) -> bool:
    if user is None or not user.is_active or not user.is_available:
        return False
    return not is_rep_busy(user.id)


def get_eligible_fallback_reps(exclude_ids: set[str] | None = None) -> list[User]:
    """Return active, available, non-busy SALES_REP users for fallback routing."""
    busy_ids = set(
        CallLog.objects.filter(status=CallStatus.ANSWERED, handled_by__isnull=False)
        .values_list("handled_by_id", flat=True)
    )
    qs = User.objects.filter(
        role=UserRole.SALES_REP,
        is_active=True,
        is_available=True,
    ).exclude(id__in=busy_ids)
    if exclude_ids:
        qs = qs.exclude(id__in=exclude_ids)
    return list(qs.order_by("first_name", "last_name", "email"))


def resolve_initial_targets(lead: Lead | None, preferred_rep: User | None = None) -> tuple[str, list[User]]:
    """Determine initial routing stage and target reps.

    Priority 1: Lead's assigned representative (or preferred_rep if no lead), if eligible.
    Priority 2: All other eligible, available, non-busy sales representatives.
    """
    primary = (lead.assigned_to if lead and lead.assigned_to_id else None) or preferred_rep
    if primary is not None and is_rep_eligible(primary):
        return "PRIMARY", [primary]

    exclude = {primary.id} if primary is not None else set()
    fallbacks = get_eligible_fallback_reps(exclude_ids=exclude)
    if fallbacks:
        return "FALLBACK", fallbacks
    return "UNANSWERED", []


def _send_group(group_name: str, payload: dict) -> None:
    layer = get_channel_layer()
    if layer is None:
        return
    try:
        async_to_sync(layer.group_send)(group_name, payload)
    except Exception:
        logger.exception("ws_group_send_failed group=%s type=%s", group_name, payload.get("type"))


def broadcast_call_claimed(*, call_log: CallLog, claimed_by: User, screen_pop: dict) -> None:
    """Notify the winning rep to keep the popup active, and dismiss all competing reps."""
    for rep_id_str in set(call_log.offered_to_ids or []):
        is_winner = str(claimed_by.id) == str(rep_id_str)
        _send_group(
            f"rep_{rep_id_str}",
            {
                "type": "call.claimed",
                "call_log_id": str(call_log.id),
                "provider_call_id": call_log.provider_call_id,
                "claimed_by_id": str(claimed_by.id),
                "claimed_by_name": claimed_by.full_name,
                "keep_active": is_winner,
                "screen_pop": screen_pop if is_winner else None,
            },
        )
    _send_group(
        "crm_supervisors",
        {
            "type": "call.claimed",
            "call_log_id": str(call_log.id),
            "provider_call_id": call_log.provider_call_id,
            "claimed_by_id": str(claimed_by.id),
            "claimed_by_name": claimed_by.full_name,
            "keep_active": True,
            "screen_pop": screen_pop,
        },
    )


def broadcast_call_ended(*, call_log: CallLog, final_status: str) -> None:
    """Notify all offered reps, handler, and supervisors to close active/incoming popups."""
    target_ids = set(call_log.offered_to_ids or [])
    if call_log.handled_by_id:
        target_ids.add(str(call_log.handled_by_id))
    if call_log.representative_id:
        target_ids.add(str(call_log.representative_id))

    payload = {
        "type": "call.ended",
        "call_log_id": str(call_log.id),
        "provider_call_id": call_log.provider_call_id,
        "status": final_status,
        "duration_seconds": call_log.duration_seconds,
    }
    for rep_id_str in target_ids:
        _send_group(f"rep_{rep_id_str}", payload)
    _send_group("crm_supervisors", payload)


def claim_call_atomically(*, call_id, rep: User) -> tuple[bool, str, CallLog | None]:
    """Atomically claim a RINGING call using SELECT ... FOR UPDATE (first acceptance wins)."""
    with transaction.atomic():
        call_log = (
            CallLog.objects.select_for_update(of=("self",))
            .select_related("lead", "lead__pipeline", "lead__assigned_to", "representative", "handled_by")
            .filter(id=call_id)
            .first()
        )
        if call_log is None:
            return False, "NOT_FOUND", None

        offered = set(call_log.offered_to_ids or [])
        if (
            rep.role == UserRole.SALES_REP
            and str(rep.id) not in offered
            and call_log.representative_id != rep.id
        ):
            return False, "NOT_OFFERED", call_log

        if call_log.status != CallStatus.RINGING:
            return False, "ALREADY_CLAIMED_OR_ENDED", call_log

        if call_log.handled_by_id is not None and call_log.handled_by_id != rep.id:
            return False, "ALREADY_CLAIMED", call_log

        now = timezone.now()
        call_log.status = CallStatus.ANSWERED
        call_log.handled_by = rep
        call_log.representative = rep
        call_log.answered_at = now
        call_log.routing_stage = "CLAIMED"
        call_log.escalation_due_at = None
        call_log.save(
            update_fields=[
                "status",
                "handled_by",
                "representative",
                "answered_at",
                "routing_stage",
                "escalation_due_at",
                "updated_at",
            ]
        )
        return True, "CLAIMED", call_log


def reject_call_atomically(*, call_id, rep: User) -> tuple[bool, str, CallLog | None]:
    with transaction.atomic():
        call_log = CallLog.objects.select_for_update(of=("self",)).select_related("lead").filter(id=call_id).first()
        if call_log is None:
            return False, "NOT_FOUND", None
        offered = set(call_log.offered_to_ids or [])
        if (
            rep.role == UserRole.SALES_REP
            and str(rep.id) not in offered
            and call_log.representative_id != rep.id
        ):
            return False, "NOT_OFFERED", call_log
        if call_log.status != CallStatus.RINGING:
            return False, "INVALID_STATE", call_log

        call_log.status = CallStatus.REJECTED
        call_log.handled_by = rep
        call_log.ended_at = timezone.now()
        call_log.routing_stage = "UNANSWERED"
        call_log.escalation_due_at = None
        call_log.save(
            update_fields=["status", "handled_by", "ended_at", "routing_stage", "escalation_due_at", "updated_at"]
        )
        _record_terminal_activity(call_log, rep)
        return True, "REJECTED", call_log


def end_call_atomically(*, call_id, actor: User) -> tuple[bool, str, CallLog | None]:
    with transaction.atomic():
        call_log = CallLog.objects.select_for_update(of=("self",)).select_related("lead").filter(id=call_id).first()
        if call_log is None:
            return False, "NOT_FOUND", None

        if actor.role == UserRole.SALES_REP:
            is_owner = (
                call_log.handled_by_id == actor.id
                or call_log.representative_id == actor.id
                or str(actor.id) in set(call_log.offered_to_ids or [])
            )
            if not is_owner:
                return False, "NOT_ALLOWED", call_log

        if call_log.status not in {CallStatus.RINGING, CallStatus.ANSWERED}:
            return False, "ALREADY_ENDED", call_log

        now = timezone.now()
        if call_log.answered_at:
            duration = max(0, int((now - call_log.answered_at).total_seconds()))
            call_log.duration_seconds = duration
            call_log.status = CallStatus.COMPLETED
        else:
            call_log.status = (
                CallStatus.MISSED
                if call_log.direction == CallDirection.INBOUND
                else CallStatus.CANCELLED
            )
        call_log.ended_at = now
        call_log.escalation_due_at = None
        if call_log.handled_by_id is None and actor.role == UserRole.SALES_REP:
            call_log.handled_by = actor
        call_log.save(
            update_fields=["status", "duration_seconds", "ended_at", "escalation_due_at", "handled_by", "updated_at"]
        )
        _record_terminal_activity(call_log, actor)
        return True, call_log.status, call_log


def escalate_or_miss_call(*, call_id, now=None, require_due: bool = False) -> tuple[str, list[User], CallLog | None]:
    """Escalate an unanswered PRIMARY call to eligible fallback reps, or mark MISSED.

    Safe under duplicate/delayed invocations: re-validates RINGING status and
    optional `escalation_due_at <= now` inside a row-level lock.
    """
    current_time = now or timezone.now()
    with transaction.atomic():
        call_log = (
            CallLog.objects.select_for_update(of=("self",))
            .select_related("lead", "lead__pipeline", "lead__assigned_to")
            .filter(id=call_id)
            .first()
        )
        if call_log is None:
            return "NOT_FOUND", [], None
        if call_log.status != CallStatus.RINGING:
            return "NOT_RINGING", [], call_log
        if require_due:
            if call_log.escalation_due_at is None or call_log.escalation_due_at > current_time:
                return "NOT_DUE", [], call_log

        already_offered = set(call_log.offered_to_ids or [])
        if call_log.routing_stage == "PRIMARY":
            fallbacks = get_eligible_fallback_reps(exclude_ids=already_offered)
            if fallbacks:
                new_ids = list(already_offered | {str(r.id) for r in fallbacks})
                call_log.offered_to_ids = new_ids
                call_log.routing_stage = "FALLBACK"
                call_log.escalation_due_at = current_time + timedelta(
                    seconds=call_log.routing_timeout_seconds or get_routing_timeout_seconds()
                )
                call_log.save(
                    update_fields=[
                        "offered_to_ids",
                        "routing_stage",
                        "escalation_due_at",
                        "updated_at",
                    ]
                )
                return "FALLBACK", fallbacks, call_log

        call_log.status = CallStatus.MISSED
        call_log.routing_stage = "UNANSWERED"
        call_log.escalation_due_at = None
        call_log.ended_at = current_time
        call_log.save(
            update_fields=[
                "status",
                "routing_stage",
                "escalation_due_at",
                "ended_at",
                "updated_at",
            ]
        )
        _record_terminal_activity(call_log, None)
        return "MISSED", [], call_log


def process_due_escalations(now=None) -> list[dict]:
    """Process all overdue RINGING calls whose `escalation_due_at <= now`."""
    from .services import broadcast_call_to_users

    current_time = now or timezone.now()
    due_ids = list(
        CallLog.objects.filter(
            status=CallStatus.RINGING,
            escalation_due_at__isnull=False,
            escalation_due_at__lte=current_time,
        )
        .order_by("escalation_due_at")
        .values_list("id", flat=True)
    )

    results = []
    for call_id in due_ids:
        outcome, new_targets, call_log = escalate_or_miss_call(
            call_id=call_id,
            now=current_time,
            require_due=True,
        )
        if outcome == "FALLBACK" and call_log is not None:
            broadcast_call_to_users(
                normalized_phone=call_log.normalized_phone_number,
                lead=call_log.lead,
                call_log=call_log,
                event_type="incoming_call",
                target_users=new_targets,
            )
            schedule_escalation_check(
                call_id=call_log.id,
                delay_seconds=call_log.routing_timeout_seconds or get_routing_timeout_seconds(),
            )
        elif outcome == "MISSED" and call_log is not None:
            broadcast_call_ended(call_log=call_log, final_status="MISSED")
        results.append({"call_id": str(call_id), "outcome": outcome})
    return results


def schedule_escalation_check(call_id, delay_seconds: int) -> None:
    """Schedule a daemon timer to trigger escalation check after timeout.

    Safe to run concurrently with the `process_call_escalations` command because
    `escalate_or_miss_call` verifies both status and `escalation_due_at` under a lock.
    """
    if not getattr(settings, "CALL_ESCALATION_AUTO_TIMER", True):
        return

    def _run():
        try:
            process_due_escalations()
        except Exception:
            logger.exception("auto_escalation_timer_failed call_id=%s", call_id)

    timer = threading.Timer(max(1, delay_seconds), _run)
    timer.daemon = True
    timer.start()


def _record_terminal_activity(call_log: CallLog, actor: User | None) -> None:
    if call_log.lead_id is None:
        return
    marker = f"[call:{call_log.provider}:{call_log.provider_call_id}:{call_log.status}]"
    if LeadActivity.objects.filter(
        lead_id=call_log.lead_id,
        activity_type=ActivityType.CALL,
        description__contains=marker,
    ).exists():
        return
    dur = f" ({call_log.duration_seconds}s)" if call_log.duration_seconds is not None else ""
    LeadActivity.objects.create(
        lead_id=call_log.lead_id,
        activity_type=ActivityType.CALL,
        description=f"{call_log.direction} call {call_log.status}{dur} via {call_log.provider} {marker}",
        performed_by=actor or call_log.handled_by or call_log.representative,
    )
