"""Stage 10 tests: dummy data seeding, operational isolation, simulator classification & HTTP 500 regression."""

from __future__ import annotations

from datetime import datetime, timezone

from django.conf import settings
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.calls.models import CallDirection, CallLog
from apps.pipelines.models import Pipeline, PipelineSourceType

from .models import Lead


@override_settings(DEBUG=True)
class Stage10DemoSeedCommandTests(APITestCase):
    def test_seed_demo_data_is_repeatable_and_marks_all_demo(self):
        call_command("seed_demo_data")
        first_leads = Lead.objects.filter(is_demo=True).count()
        first_pipelines = Pipeline.objects.filter(is_demo=True).count()
        first_calls = CallLog.objects.filter(provider="demo", is_demo=True).count()

        self.assertEqual(first_leads, 72)
        self.assertEqual(first_pipelines, 6)
        self.assertGreaterEqual(first_calls, 110)
        self.assertTrue(
            CallLog.objects.filter(is_demo=True, direction=CallDirection.INBOUND).exists()
        )
        self.assertTrue(
            CallLog.objects.filter(is_demo=True, direction=CallDirection.OUTBOUND).exists()
        )
        # No genuine operational records should be created by the demo seeder.
        self.assertEqual(Lead.objects.filter(is_demo=False).count(), 0)
        self.assertEqual(Pipeline.objects.filter(is_demo=False).count(), 0)
        self.assertEqual(CallLog.objects.filter(is_demo=False).count(), 0)

        # Rerunning must be idempotent (zero duplicates).
        call_command("seed_demo_data")
        self.assertEqual(Lead.objects.filter(is_demo=True).count(), first_leads)
        self.assertEqual(Pipeline.objects.filter(is_demo=True).count(), first_pipelines)
        self.assertEqual(CallLog.objects.filter(provider="demo", is_demo=True).count(), first_calls)


class Stage10InternalEventIngestionRegressionTests(APITestCase):
    """Regression test preventing HTTP 500 NotNullViolation on routing columns."""

    def setUp(self):
        self.rep = User.objects.create_user(
            username="regrep",
            email="reg.rep@example.com",
            password="StrongPassword!123",
            role=UserRole.SALES_REP,
            is_available=True,
        )
        self.pipeline = Pipeline.objects.create(
            name="Meta Ads Live",
            source_type=PipelineSourceType.META_ADS,
            is_active=True,
        )
        self.lead = Lead.objects.create(
            full_name="Regression Caller",
            phone_number="+919876500911",
            pipeline=self.pipeline,
            assigned_to=self.rep,
        )

    def test_internal_incoming_event_populates_non_null_routing_fields(self):
        response = self.client.post(
            reverse("calls:internal-event-ingest"),
            {
                "provider_event_id": "evt-s10-reg-001",
                "provider_call_id": "call-s10-reg-001",
                "provider": "mock",
                "event_type": "incoming_call",
                "direction": "inbound",
                "from_number": "+919876500911",
                "to_number": "+14155550100",
                "occurred_at": datetime.now(timezone.utc).isoformat(),
                "metadata": {"source": "call_simulator"},
            },
            format="json",
            HTTP_X_INTERNAL_SERVICE_TOKEN=settings.INTERNAL_SERVICE_TOKEN,
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        call = CallLog.objects.get(provider_call_id="call-s10-reg-001")
        self.assertIsNotNone(call.offered_to_ids)
        self.assertIsNotNone(call.routing_stage)
        self.assertIsNotNone(call.routing_timeout_seconds)
        self.assertEqual(call.lead_id, self.lead.id)
        self.assertIn(str(self.rep.id), call.offered_to_ids)
        self.assertTrue(call.is_demo)


class Stage10DemoDataSeparationTests(APITestCase):
    """Confirms is_demo=True records are excluded from operational views but usable in simulator."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="sep_admin",
            email="demo.admin.sep@example.com",
            password="StrongPassword!123",
            role=UserRole.ADMIN,
        )
        self.demo_pipeline = Pipeline.objects.create(
            name="[DEMO] Seeded Pipeline",
            source_type=PipelineSourceType.WEBINAR,
            is_active=True,
            is_demo=True,
        )
        self.real_pipeline = Pipeline.objects.create(
            name="Enterprise Inbound",
            source_type=PipelineSourceType.WEBSITE,
            is_active=True,
            is_demo=False,
        )
        self.demo_lead = Lead.objects.create(
            full_name="Demo Sample Lead",
            phone_number="+919876509901",
            pipeline=self.demo_pipeline,
            is_demo=True,
        )
        self.real_lead = Lead.objects.create(
            full_name="Genuine Buyer",
            phone_number="+919876509902",
            pipeline=self.real_pipeline,
            is_demo=False,
        )
        LeadActivity.objects.create(
            lead=self.demo_lead,
            activity_type=ActivityType.NOTE,
            description="Demo activity should stay hidden.",
            performed_by=self.admin,
        )
        now = datetime.now(timezone.utc)
        CallLog.objects.create(
            lead=self.demo_lead,
            phone_number=self.demo_lead.phone_number,
            direction="INBOUND",
            status="COMPLETED",
            provider="demo",
            provider_call_id="sep-demo-call-1",
            started_at=now,
            is_demo=True,
        )
        CallLog.objects.create(
            lead=self.real_lead,
            phone_number=self.real_lead.phone_number,
            direction="INBOUND",
            status="COMPLETED",
            provider="twilio",
            provider_call_id="sep-real-call-1",
            started_at=now,
            is_demo=False,
        )

    def test_operational_endpoints_exclude_demo_and_keep_genuine_records(self):
        self.client.force_authenticate(user=self.admin)

        leads_res = self.client.get(reverse("leads:lead-list"))
        self.assertEqual(leads_res.status_code, status.HTTP_200_OK)
        self.assertEqual(leads_res.data["count"], 1)
        self.assertEqual(leads_res.data["results"][0]["full_name"], "Genuine Buyer")

        pipes_res = self.client.get(reverse("pipelines:pipeline-list"))
        self.assertEqual(pipes_res.status_code, status.HTTP_200_OK)
        self.assertEqual(pipes_res.data["count"], 1)
        self.assertEqual(pipes_res.data["results"][0]["name"], "Enterprise Inbound")
        self.assertEqual(pipes_res.data["results"][0]["lead_count"], 1)

        calls_res = self.client.get(reverse("calls:call-list"))
        self.assertEqual(calls_res.status_code, status.HTTP_200_OK)
        self.assertEqual(calls_res.data["count"], 1)
        self.assertEqual(calls_res.data["results"][0]["provider_call_id"], "sep-real-call-1")

        # Simulator endpoint exposes both demo and genuine customers/pipelines for testing.
        sim_res = self.client.get(reverse("calls:simulator-leads"))
        self.assertEqual(sim_res.status_code, status.HTTP_200_OK)
        sim_names = {row["full_name"] for row in sim_res.data["leads"]}
        self.assertEqual(sim_names, {"Demo Sample Lead", "Genuine Buyer"})
        self.assertEqual(len(sim_res.data["pipelines"]), 2)

        dash_res = self.client.get(reverse("common:dashboard-summary"))
        self.assertEqual(dash_res.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_res.data["total_leads"], 1)
        self.assertEqual(dash_res.data["active_pipelines"], 1)
        self.assertEqual(dash_res.data["total_calls"], 1)
        self.assertEqual(len(dash_res.data["recent_activities"]), 0)

    def test_empty_genuine_state_returns_zeroes_without_demo_fallback(self):
        self.real_lead.delete()
        self.real_pipeline.delete()
        CallLog.objects.filter(is_demo=False).delete()

        self.client.force_authenticate(user=self.admin)
        dash_res = self.client.get(reverse("common:dashboard-summary"))
        self.assertEqual(dash_res.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_res.data["total_leads"], 0)
        self.assertEqual(dash_res.data["new_leads"], 0)
        self.assertEqual(dash_res.data["converted_leads"], 0)
        self.assertEqual(dash_res.data["active_pipelines"], 0)
        self.assertEqual(dash_res.data["total_calls"], 0)
        self.assertEqual(dash_res.data["recent_activities"], [])

        leads_res = self.client.get(reverse("leads:lead-list"))
        self.assertEqual(leads_res.data["count"], 0)
        self.assertEqual(leads_res.data["results"], [])

        pipes_res = self.client.get(reverse("pipelines:pipeline-list"))
        self.assertEqual(pipes_res.data["count"], 0)
        self.assertEqual(pipes_res.data["results"], [])


class Stage10SimulatorClassificationTests(APITestCase):
    """Ensures all mock simulator calls are marked is_demo=True while real providers stay False."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="cls_admin",
            email="cls.admin@example.com",
            password="StrongPassword!123",
            role=UserRole.ADMIN,
        )
        self.rep = User.objects.create_user(
            username="cls_rep",
            email="cls.rep@example.com",
            password="StrongPassword!123",
            role=UserRole.SALES_REP,
            is_available=True,
        )
        self.pipeline = Pipeline.objects.create(
            name="Real Inbound",
            source_type=PipelineSourceType.WEBSITE,
            is_active=True,
            is_demo=False,
        )
        self.lead = Lead.objects.create(
            full_name="Real Lead",
            phone_number="+919876509950",
            pipeline=self.pipeline,
            assigned_to=self.rep,
            is_demo=False,
        )

    def _ingest(self, provider: str, call_id: str, event_id: str, phone: str):
        return self.client.post(
            reverse("calls:internal-event-ingest"),
            {
                "provider": provider,
                "provider_event_id": event_id,
                "provider_call_id": call_id,
                "event_type": "incoming_call",
                "direction": "inbound",
                "from_number": phone,
                "to_number": "+14155550100",
                "occurred_at": datetime.now(timezone.utc).isoformat(),
                "metadata": {"source": "call_simulator" if provider == "mock" else "provider_webhook"},
            },
            format="json",
            HTTP_X_INTERNAL_SERVICE_TOKEN=settings.INTERNAL_SERVICE_TOKEN,
        )

    def test_mock_known_and_unknown_calls_marked_demo_while_real_provider_visible(self):
        r_known = self._ingest("mock", "cls-mock-known", "cls-e1", self.lead.phone_number)
        self.assertEqual(r_known.status_code, status.HTTP_200_OK)
        self.assertTrue(CallLog.objects.get(provider_call_id="cls-mock-known").is_demo)

        r_unknown = self._ingest("mock", "cls-mock-unknown", "cls-e2", "+14155559988")
        self.assertEqual(r_unknown.status_code, status.HTTP_200_OK)
        self.assertTrue(CallLog.objects.get(provider_call_id="cls-mock-unknown").is_demo)

        r_real = self._ingest("twilio", "cls-real-1", "cls-e3", self.lead.phone_number)
        self.assertEqual(r_real.status_code, status.HTTP_200_OK)
        self.assertFalse(CallLog.objects.get(provider_call_id="cls-real-1").is_demo)

        self.client.force_authenticate(user=self.admin)
        calls_res = self.client.get(reverse("calls:call-list"))
        self.assertEqual(calls_res.status_code, status.HTTP_200_OK)
        self.assertEqual(calls_res.data["count"], 1)
        self.assertEqual(calls_res.data["results"][0]["provider_call_id"], "cls-real-1")

        dash_res = self.client.get(reverse("common:dashboard-summary"))
        self.assertEqual(dash_res.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_res.data["total_calls"], 1)
