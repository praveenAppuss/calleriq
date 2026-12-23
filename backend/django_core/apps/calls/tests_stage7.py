from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.calls.models import CallLog, CallStatus
from apps.leads.models import Lead
from apps.pipelines.models import Pipeline


@override_settings(INTERNAL_SERVICE_TOKEN="stage7-internal-token")
class Stage7CallConsoleTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.rep1 = User.objects.create_user(
            email="s7.rep1@example.com",
            username="s7_rep1",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
        )
        self.rep2 = User.objects.create_user(
            email="s7.rep2@example.com",
            username="s7_rep2",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
        )
        self.pipeline = Pipeline.objects.create(name="Stage7 Console Pipeline")
        self.lead = Lead.objects.create(
            full_name="Console Lead",
            phone_number="+919876507001",
            email="private.lead@example.com",
            notes="Confidential sales note",
            pipeline=self.pipeline,
            assigned_to=self.rep1,
        )

    def _ingest(self, payload: dict):
        return self.client.post(
            reverse("calls:internal-event-ingest"),
            payload,
            format="json",
            HTTP_X_INTERNAL_SERVICE_TOKEN="stage7-internal-token",
        )

    def test_call_rejected_and_terminal_state_guard(self) -> None:
        now = timezone.now().isoformat()
        base = {
            "provider": "twilio",
            "provider_call_id": "s7-rej-001",
            "direction": "inbound",
            "from_number": self.lead.phone_number,
            "to_number": "+14155550100",
            "representative_email": self.rep1.email,
            "occurred_at": now,
        }
        r1 = self._ingest({**base, "provider_event_id": "s7-e1", "event_type": "incoming_call"})
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.json()["call_status"], CallStatus.RINGING)

        r2 = self._ingest({**base, "provider_event_id": "s7-e2", "event_type": "call_rejected"})
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.json()["call_status"], CallStatus.REJECTED)

        # Late/out-of-order ringing event must NOT revert REJECTED back to RINGING
        r3 = self._ingest({**base, "provider_event_id": "s7-e3", "event_type": "incoming_call"})
        self.assertEqual(r3.status_code, 200)
        self.assertTrue(r3.json().get("ignored_transition"))
        self.assertEqual(CallLog.objects.get(provider_call_id="s7-rej-001").status, CallStatus.REJECTED)

        self.assertEqual(
            LeadActivity.objects.filter(lead=self.lead, activity_type=ActivityType.CALL).count(),
            1,
        )

        # History endpoint filters by status=REJECTED
        self.client.force_authenticate(user=self.rep1)
        hist = self.client.get(reverse("calls:call-list"), {"status": "REJECTED"})
        self.assertEqual(hist.status_code, 200)
        self.assertEqual(hist.json()["count"], 1)

    def test_screen_pop_hides_email_and_notes_from_other_rep(self) -> None:
        self.client.force_authenticate(user=self.rep1)
        owner = self.client.get(reverse("calls:screen-pop-lookup"), {"phone": self.lead.phone_number})
        self.assertEqual(owner.status_code, 200)
        self.assertEqual(owner.json()["email"], "private.lead@example.com")
        self.assertEqual(owner.json()["notes"], "Confidential sales note")

        self.client.force_authenticate(user=self.rep2)
        other = self.client.get(reverse("calls:screen-pop-lookup"), {"phone": self.lead.phone_number})
        self.assertEqual(other.status_code, 200)
        self.assertIsNone(other.json()["email"])
        self.assertIsNone(other.json()["notes"])
        self.assertFalse(other.json()["can_view_lead"])
