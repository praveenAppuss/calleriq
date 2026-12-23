from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.calls.models import CallDirection, CallLog, CallStatus
from apps.leads.models import Lead
from apps.pipelines.models import Pipeline, PipelineSourceType


@override_settings(
    INTERNAL_SERVICE_TOKEN="stage9-internal-token",
    CALL_ROUTING_TIMEOUT_SECONDS=15,
)
class Stage9SmartRoutingTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.manager = User.objects.create_user(
            email="s9.manager@example.com",
            username="s9_mgr",
            password="StrongPassword!1",
            role=UserRole.MANAGER,
        )
        self.rep1 = User.objects.create_user(
            email="s9.rep1@example.com",
            username="s9_rep1",
            password="StrongPassword!1",
            first_name="Rahul",
            last_name="One",
            role=UserRole.SALES_REP,
            is_available=True,
        )
        self.rep2 = User.objects.create_user(
            email="s9.rep2@example.com",
            username="s9_rep2",
            password="StrongPassword!1",
            first_name="Priya",
            last_name="Two",
            role=UserRole.SALES_REP,
            is_available=True,
        )
        self.pipeline = Pipeline.objects.create(
            name="Webinar S9",
            source_type=PipelineSourceType.WEBINAR,
        )
        self.lead = Lead.objects.create(
            full_name="DB Identified Lead",
            phone_number="+919876509001",
            location="Kochi, IN",
            pipeline=self.pipeline,
            assigned_to=self.rep1,
        )

    def _ingest_incoming(self, call_id: str, event_id: str, phone: str):
        return self.client.post(
            reverse("calls:internal-event-ingest"),
            {
                "provider": "mock",
                "provider_event_id": event_id,
                "provider_call_id": call_id,
                "event_type": "incoming_call",
                "direction": "inbound",
                "from_number": phone,
                "to_number": "+14155550100",
                "occurred_at": timezone.now().isoformat(),
            },
            format="json",
            HTTP_X_INTERNAL_SERVICE_TOKEN="stage9-internal-token",
        )

    def test_priority_1_routes_to_available_assigned_rep(self) -> None:
        resp = self._ingest_incoming("s9-c1", "s9-e1", self.lead.phone_number)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["routing_stage"], "PRIMARY")
        self.assertEqual(resp.json()["offered_to_ids"], [str(self.rep1.id)])

    def test_priority_2_fallback_when_assigned_rep_unavailable(self) -> None:
        self.rep1.is_available = False
        self.rep1.save(update_fields=["is_available"])

        resp = self._ingest_incoming("s9-c2", "s9-e2", self.lead.phone_number)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["routing_stage"], "FALLBACK")
        self.assertEqual(resp.json()["offered_to_ids"], [str(self.rep2.id)])

    def test_first_accept_wins_and_end_call_computes_duration(self) -> None:
        # Both reps eligible via fallback when rep1 unavailable
        rep3 = User.objects.create_user(
            email="s9.rep3@example.com",
            username="s9_rep3",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
            is_available=True,
        )
        self.rep1.is_available = False
        self.rep1.save(update_fields=["is_available"])

        ing = self._ingest_incoming("s9-c3", "s9-e3", self.lead.phone_number)
        call_id = ing.json()["call_log_id"]

        # rep2 accepts first -> wins
        self.client.force_authenticate(user=self.rep2)
        win = self.client.post(reverse("calls:call-accept", kwargs={"id": call_id}))
        self.assertEqual(win.status_code, 200)
        self.assertEqual(win.json()["status"], "CLAIMED")
        self.assertEqual(win.json()["call_status"], CallStatus.ANSWERED)

        # rep3 tries to accept same call -> 409 Conflict
        self.client.force_authenticate(user=rep3)
        lose = self.client.post(reverse("calls:call-accept", kwargs={"id": call_id}))
        self.assertEqual(lose.status_code, 409)

        # rep2 ends call -> COMPLETED with handled_by=rep2
        self.client.force_authenticate(user=self.rep2)
        ended = self.client.post(reverse("calls:call-end", kwargs={"id": call_id}))
        self.assertEqual(ended.status_code, 200)
        self.assertEqual(ended.json()["status"], CallStatus.COMPLETED)
        call = CallLog.objects.get(id=call_id)
        self.assertEqual(call.handled_by_id, self.rep2.id)

    def test_escalate_primary_to_fallback_then_missed(self) -> None:
        ing = self._ingest_incoming("s9-c4", "s9-e4", self.lead.phone_number)
        call_id = ing.json()["call_log_id"]

        self.client.force_authenticate(user=self.manager)
        esc = self.client.post(reverse("calls:call-escalate", kwargs={"id": call_id}))
        self.assertEqual(esc.status_code, 200)
        self.assertEqual(esc.json()["outcome"], "FALLBACK")

        miss = self.client.post(reverse("calls:call-escalate", kwargs={"id": call_id}))
        self.assertEqual(miss.status_code, 200)
        self.assertEqual(miss.json()["outcome"], "MISSED")
        self.assertEqual(CallLog.objects.get(id=call_id).status, CallStatus.MISSED)

    def test_screen_pop_returns_real_db_counts_and_simulator_leads(self) -> None:
        CallLog.objects.create(
            lead=self.lead,
            phone_number=self.lead.phone_number,
            representative=self.rep1,
            handled_by=self.rep1,
            direction=CallDirection.INBOUND,
            status=CallStatus.COMPLETED,
            provider="demo",
            provider_call_id="s9-hist-1",
            started_at=timezone.now(),
            duration_seconds=30,
        )
        CallLog.objects.create(
            lead=self.lead,
            phone_number=self.lead.phone_number,
            representative=self.rep2,
            handled_by=self.rep2,
            direction=CallDirection.OUTBOUND,
            status=CallStatus.COMPLETED,
            provider="demo",
            provider_call_id="s9-hist-2",
            started_at=timezone.now(),
            duration_seconds=55,
        )

        self.client.force_authenticate(user=self.rep1)
        pop = self.client.get(reverse("calls:screen-pop-lookup"), {"phone": self.lead.phone_number})
        self.assertEqual(pop.status_code, 200)
        data = pop.json()
        self.assertEqual(data["pipeline_source"], PipelineSourceType.WEBINAR)
        self.assertEqual(data["incoming_call_count"], 1)
        self.assertEqual(data["outgoing_call_count"], 1)
        self.assertEqual(len(data["previous_handlers"]), 2)

        denied_sim = self.client.get(reverse("calls:simulator-leads"))
        self.assertEqual(denied_sim.status_code, 403)

        self.client.force_authenticate(user=self.manager)
        sim = self.client.get(reverse("calls:simulator-leads"))
        self.assertEqual(sim.status_code, 200)
        self.assertEqual(len(sim.json()["leads"]), 1)
        self.assertEqual(sim.json()["leads"][0]["pipeline_source"], PipelineSourceType.WEBINAR)
