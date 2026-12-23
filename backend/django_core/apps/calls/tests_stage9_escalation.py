"""Deterministic tests for automatic PostgreSQL-backed call escalation."""

from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.calls.models import CallLog, CallStatus
from apps.calls.routing import process_due_escalations
from apps.leads.models import Lead
from apps.pipelines.models import Pipeline, PipelineSourceType


@override_settings(
    INTERNAL_SERVICE_TOKEN="esc-internal-token",
    CALL_ROUTING_TIMEOUT_SECONDS=15,
    CALL_ESCALATION_AUTO_TIMER=False,
)
class AutomaticCallEscalationTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.rep1 = User.objects.create_user(
            email="esc.rep1@example.com",
            username="esc_rep1",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
            is_available=True,
        )
        self.rep2 = User.objects.create_user(
            email="esc.rep2@example.com",
            username="esc_rep2",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
            is_available=True,
        )
        self.pipeline = Pipeline.objects.create(
            name="Escalation Pipeline",
            source_type=PipelineSourceType.WEBINAR,
        )
        self.lead = Lead.objects.create(
            full_name="Escalation Lead",
            phone_number="+919876511001",
            pipeline=self.pipeline,
            assigned_to=self.rep1,
        )
        self.t0 = timezone.now()

    def _incoming(self, call_id: str, event_id: str):
        return self.client.post(
            reverse("calls:internal-event-ingest"),
            {
                "provider": "mock",
                "provider_event_id": event_id,
                "provider_call_id": call_id,
                "event_type": "incoming_call",
                "direction": "inbound",
                "from_number": self.lead.phone_number,
                "to_number": "+14155550100",
                "occurred_at": self.t0.isoformat(),
            },
            format="json",
            HTTP_X_INTERNAL_SERVICE_TOKEN="esc-internal-token",
        )

    def test_assigned_rep_accepts_before_timeout_cancels_escalation(self) -> None:
        ing = self._incoming("esc-c1", "esc-e1")
        call_id = ing.json()["call_log_id"]

        self.client.force_authenticate(user=self.rep1)
        acc = self.client.post(reverse("calls:call-accept", kwargs={"id": call_id}))
        self.assertEqual(acc.status_code, 200)

        call = CallLog.objects.get(id=call_id)
        self.assertIsNone(call.escalation_due_at)

        # Running processor well past timeout does nothing
        results = process_due_escalations(now=self.t0 + timedelta(seconds=60))
        self.assertEqual(results, [])
        call.refresh_from_db()
        self.assertEqual(call.status, CallStatus.ANSWERED)

    def test_unanswered_primary_escalates_to_fallback_then_missed(self) -> None:
        ing = self._incoming("esc-c2", "esc-e2")
        call_id = ing.json()["call_log_id"]

        # Before timeout: nothing due
        self.assertEqual(process_due_escalations(now=self.t0 + timedelta(seconds=5)), [])

        # At timeout: PRIMARY -> FALLBACK (offered to rep2)
        res1 = process_due_escalations(now=self.t0 + timedelta(seconds=16))
        self.assertEqual(res1, [{"call_id": call_id, "outcome": "FALLBACK"}])
        call = CallLog.objects.get(id=call_id)
        self.assertEqual(call.routing_stage, "FALLBACK")
        self.assertIn(str(self.rep2.id), call.offered_to_ids)

        # Duplicate job right after escalation is a safe no-op
        self.assertEqual(process_due_escalations(now=self.t0 + timedelta(seconds=17)), [])

        # After second timeout with no acceptance -> MISSED
        res2 = process_due_escalations(now=self.t0 + timedelta(seconds=35))
        self.assertEqual(res2, [{"call_id": call_id, "outcome": "MISSED"}])
        call.refresh_from_db()
        self.assertEqual(call.status, CallStatus.MISSED)
        self.assertIsNone(call.escalation_due_at)

    def test_rejected_or_ended_call_never_escalates(self) -> None:
        ing = self._incoming("esc-c3", "esc-e3")
        call_id = ing.json()["call_log_id"]

        self.client.force_authenticate(user=self.rep1)
        self.assertEqual(self.client.post(reverse("calls:call-reject", kwargs={"id": call_id})).status_code, 200)
        self.assertEqual(process_due_escalations(now=self.t0 + timedelta(seconds=60)), [])
        self.assertEqual(CallLog.objects.get(id=call_id).status, CallStatus.REJECTED)

    def test_no_available_rep_marks_missed_immediately_on_timeout(self) -> None:
        self.rep1.is_available = False
        self.rep1.save(update_fields=["is_available"])
        self.rep2.is_available = False
        self.rep2.save(update_fields=["is_available"])

        ing = self._incoming("esc-c4", "esc-e4")
        call_id = ing.json()["call_log_id"]

        res = process_due_escalations(now=self.t0 + timedelta(seconds=20))
        self.assertEqual(res, [{"call_id": call_id, "outcome": "MISSED"}])
        self.assertEqual(CallLog.objects.get(id=call_id).status, CallStatus.MISSED)

    def test_management_command_runs_cleanly(self) -> None:
        call_command("process_call_escalations")
