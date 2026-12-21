from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.calls.models import CallEvent, CallLog, CallStatus
from apps.leads.models import Lead
from apps.pipelines.models import Pipeline
from config.asgi import application


@override_settings(
    INTERNAL_SERVICE_TOKEN="stage5-test-internal-token",
)
class Stage5CallIngestionAndScreenPopTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="s5.admin@example.com",
            username="s5_admin",
            password="StrongPassword!1",
            role=UserRole.ADMIN,
        )
        self.rep1 = User.objects.create_user(
            email="s5.rep1@example.com",
            username="s5_rep1",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
        )
        self.rep2 = User.objects.create_user(
            email="s5.rep2@example.com",
            username="s5_rep2",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
        )
        self.pipeline = Pipeline.objects.create(name="Stage5 Inbound Pipeline")
        self.lead = Lead.objects.create(
            full_name="Stage5 Caller",
            phone_number="+919876540001",
            location="Kochi, IN",
            pipeline=self.pipeline,
            assigned_to=self.rep1,
        )

    def _post_internal(self, payload: dict, token: str = "stage5-test-internal-token"):
        return self.client.post(
            reverse("calls:internal-event-ingest"),
            payload,
            format="json",
            HTTP_X_INTERNAL_SERVICE_TOKEN=token,
        )

    def test_internal_endpoint_rejects_missing_or_invalid_token(self) -> None:
        resp = self.client.post(reverse("calls:internal-event-ingest"), {}, format="json")
        self.assertEqual(resp.status_code, 403)
        bad = self._post_internal({}, token="wrong-token")
        self.assertEqual(bad.status_code, 403)

    def test_call_lifecycle_deduplication_and_activity_logging(self) -> None:
        now = timezone.now().isoformat()
        base = {
            "provider": "mock",
            "provider_call_id": "s5-call-001",
            "direction": "inbound",
            "from_number": "+91 98765 40001",
            "to_number": "+14155550100",
            "representative_email": self.rep1.email,
            "occurred_at": now,
        }

        inc = self._post_internal({**base, "provider_event_id": "s5-evt-1", "event_type": "incoming_call"})
        self.assertEqual(inc.status_code, 200)
        self.assertFalse(inc.json()["duplicate"])
        self.assertEqual(inc.json()["caller_type"], "KNOWN_LEAD")
        self.assertEqual(inc.json()["call_status"], CallStatus.RINGING)

        # Replay exact same event_id -> duplicate=True, no new CallEvent
        dup = self._post_internal({**base, "provider_event_id": "s5-evt-1", "event_type": "incoming_call"})
        self.assertEqual(dup.status_code, 200)
        self.assertTrue(dup.json()["duplicate"])
        self.assertEqual(CallEvent.objects.filter(provider_event_id="s5-evt-1").count(), 1)

        ans = self._post_internal({**base, "provider_event_id": "s5-evt-2", "event_type": "call_answered"})
        self.assertEqual(ans.status_code, 200)
        self.assertEqual(ans.json()["call_status"], CallStatus.ANSWERED)

        done = self._post_internal(
            {
                **base,
                "provider_event_id": "s5-evt-3",
                "event_type": "call_completed",
                "duration_seconds": 87,
            }
        )
        self.assertEqual(done.status_code, 200)
        self.assertEqual(done.json()["call_status"], CallStatus.COMPLETED)

        call_log = CallLog.objects.get(provider="mock", provider_call_id="s5-call-001")
        self.assertEqual(call_log.duration_seconds, 87)
        self.assertEqual(call_log.lead_id, self.lead.id)
        self.assertEqual(
            LeadActivity.objects.filter(lead=self.lead, activity_type=ActivityType.CALL).count(),
            1,
        )

    def test_unknown_caller_creates_no_lead(self) -> None:
        initial_leads = Lead.objects.count()
        resp = self._post_internal(
            {
                "provider": "mock",
                "provider_event_id": "s5-unknown-1",
                "provider_call_id": "s5-call-unknown",
                "event_type": "incoming_call",
                "direction": "inbound",
                "from_number": "+14155559977",
                "to_number": "+14155550100",
                "representative_email": self.rep1.email,
                "occurred_at": timezone.now().isoformat(),
            }
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["caller_type"], "NEW_CALLER")
        self.assertEqual(Lead.objects.count(), initial_leads)

    def test_least_privilege_screen_pop_lookup(self) -> None:
        # Owner gets full caller card + lead_id
        self.client.force_authenticate(user=self.rep1)
        owner = self.client.get(reverse("calls:screen-pop-lookup"), {"phone": "+919876540001"})
        self.assertEqual(owner.status_code, 200)
        self.assertTrue(owner.json()["can_view_lead"])
        self.assertEqual(owner.json()["lead_id"], str(self.lead.id))
        self.assertEqual(owner.json()["phone_number"], "+919876540001")

        # Other sales rep gets masked phone, NO lead_id, NO lead_status
        self.client.force_authenticate(user=self.rep2)
        other = self.client.get(reverse("calls:screen-pop-lookup"), {"phone": "+919876540001"})
        self.assertEqual(other.status_code, 200)
        self.assertFalse(other.json()["can_view_lead"])
        self.assertIsNone(other.json()["lead_id"])
        self.assertIsNone(other.json()["lead_status"])
        self.assertIn("*", other.json()["phone_number"])

        # Unknown number returns NEW_CALLER
        unknown = self.client.get(reverse("calls:screen-pop-lookup"), {"phone": "+442079460999"})
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(unknown.json()["caller_type"], "NEW_CALLER")

    def test_websocket_jwt_auth_and_rep_isolation(self) -> None:
        rep1_token = str(AccessToken.for_user(self.rep1))

        async def scenario():
            # Unauthenticated rejected with 4401
            bad_comm = WebsocketCommunicator(application, "/ws/calls/")
            connected, close_code = await bad_comm.connect()
            self.assertFalse(connected)
            self.assertEqual(close_code, 4401)

            # Authenticated rep1 connects cleanly
            comm = WebsocketCommunicator(application, f"/ws/calls/?token={rep1_token}")
            connected, _ = await comm.connect()
            self.assertTrue(connected)
            welcome = await comm.receive_json_from()
            self.assertEqual(welcome["type"], "connection.established")
            self.assertEqual(welcome["user_id"], str(self.rep1.id))

            await comm.send_json_to({"type": "ping"})
            pong = await comm.receive_json_from()
            self.assertEqual(pong["type"], "pong")
            await comm.disconnect()

        async_to_sync(scenario)()
