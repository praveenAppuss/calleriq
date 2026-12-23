"""Stage 10 tests: Admin-only CSV lead import and HTTP 500 call-ingestion regression."""

from __future__ import annotations

from datetime import datetime, timezone

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.calls.models import CallLog
from apps.pipelines.models import Pipeline, PipelineSourceType

from .models import Lead


class Stage10LeadImportTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="s10admin",
            email="s10.admin@example.com",
            password="StrongPassword!123",
            role=UserRole.ADMIN,
        )
        self.manager = User.objects.create_user(
            username="s10manager",
            email="s10.manager@example.com",
            password="StrongPassword!123",
            role=UserRole.MANAGER,
        )
        self.rep = User.objects.create_user(
            username="s10rep",
            email="s10.rep@example.com",
            password="StrongPassword!123",
            role=UserRole.SALES_REP,
            is_available=True,
        )
        self.pipeline = Pipeline.objects.create(
            name="Webinar Intake",
            source_type=PipelineSourceType.WEBINAR,
            is_active=True,
        )
        self.existing_lead = Lead.objects.create(
            full_name="Existing Customer",
            phone_number="+919876500900",
            email="existing@example.com",
            pipeline=self.pipeline,
            assigned_to=self.rep,
        )

    def _csv_file(self, content: str, name: str = "leads.csv") -> SimpleUploadedFile:
        return SimpleUploadedFile(
            name=name,
            content=content.encode("utf-8"),
            content_type="text/csv",
        )

    def test_preview_and_commit_csv_import(self):
        csv_text = "\n".join(
            [
                "full_name,phone_number,email,location,pipeline,assigned_to,notes",
                "Alice Prospect,+919876500901,alice@example.com,Bengaluru,Webinar Intake,s10.rep@example.com,From webinar",
                "Duplicate Lead,+91 98765 00900,dup@example.com,Mumbai,Webinar Intake,,Should skip",
                "In-File Dup,+919876500901,dup2@example.com,Delhi,Webinar Intake,,Should skip in file",
                "Bad Phone,12345,bad@example.com,Pune,Webinar Intake,,Invalid phone",
                "Bad Pipeline,+919876500902,bp@example.com,Chennai,Missing Pipeline,,Missing pipeline",
            ]
        )

        self.client.force_authenticate(user=self.admin)

        preview_res = self.client.post(
            reverse("leads:lead-import-preview"),
            {"file": self._csv_file(csv_text)},
            format="multipart",
        )
        self.assertEqual(preview_res.status_code, status.HTTP_200_OK)
        summary = preview_res.data["summary"]
        self.assertEqual(summary["total_rows"], 5)
        self.assertEqual(summary["ready_to_import"], 1)
        self.assertEqual(summary["skipped_duplicates"], 2)
        self.assertEqual(summary["failed_validation"], 2)
        # Preview must not mutate database.
        self.assertEqual(Lead.objects.count(), 1)

        commit_res = self.client.post(
            reverse("leads:lead-import"),
            {"file": self._csv_file(csv_text)},
            format="multipart",
        )
        self.assertEqual(commit_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(commit_res.data["created"], 1)
        self.assertEqual(commit_res.data["skipped_duplicates"], 2)
        self.assertEqual(commit_res.data["failed"], 2)

        self.assertEqual(Lead.objects.count(), 2)
        # Existing lead must NOT be overwritten.
        self.existing_lead.refresh_from_db()
        self.assertEqual(self.existing_lead.full_name, "Existing Customer")
        self.assertEqual(self.existing_lead.email, "existing@example.com")

        imported = Lead.objects.get(normalized_phone_number="+919876500901")
        self.assertEqual(imported.full_name, "Alice Prospect")
        self.assertEqual(imported.assigned_to, self.rep)
        self.assertTrue(
            LeadActivity.objects.filter(
                lead=imported,
                activity_type=ActivityType.NOTE,
                performed_by=self.admin,
            ).exists()
        )

    def test_non_admin_forbidden_from_csv_import(self):
        csv_text = "full_name,phone_number,pipeline\nTest,+919876500909,Webinar Intake"
        for user in (self.manager, self.rep):
            self.client.force_authenticate(user=user)
            preview_res = self.client.post(
                reverse("leads:lead-import-preview"),
                {"file": self._csv_file(csv_text)},
                format="multipart",
            )
            self.assertEqual(preview_res.status_code, status.HTTP_403_FORBIDDEN)

            commit_res = self.client.post(
                reverse("leads:lead-import"),
                {"file": self._csv_file(csv_text)},
                format="multipart",
            )
            self.assertEqual(commit_res.status_code, status.HTTP_403_FORBIDDEN)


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


class Stage10DemoDataSeparationTests(APITestCase):
    """Confirms is_demo=True records are excluded from normal operational screens."""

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
            provider="mock",
            provider_call_id="sep-real-call-1",
            started_at=now,
            is_demo=False,
        )

    def test_operational_endpoints_exclude_demo_and_keep_genuine_records(self):
        # Demo admin account itself must still be able to authenticate.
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

        sim_res = self.client.get(reverse("calls:simulator-leads"))
        self.assertEqual(sim_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(sim_res.data["leads"]), 1)
        self.assertEqual(sim_res.data["leads"][0]["full_name"], "Genuine Buyer")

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

        sim_res = self.client.get(reverse("calls:simulator-leads"))
        self.assertEqual(sim_res.data["leads"], [])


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
        # 1) Mock call matching genuine lead -> is_demo=True
        r_known = self._ingest("mock", "cls-mock-known", "cls-e1", self.lead.phone_number)
        self.assertEqual(r_known.status_code, status.HTTP_200_OK)
        self.assertTrue(CallLog.objects.get(provider_call_id="cls-mock-known").is_demo)

        # 2) Mock call from unknown number -> is_demo=True
        r_unknown = self._ingest("mock", "cls-mock-unknown", "cls-e2", "+14155559988")
        self.assertEqual(r_unknown.status_code, status.HTTP_200_OK)
        self.assertTrue(CallLog.objects.get(provider_call_id="cls-mock-unknown").is_demo)

        # 3) Real provider call -> is_demo=False
        r_real = self._ingest("twilio", "cls-real-1", "cls-e3", self.lead.phone_number)
        self.assertEqual(r_real.status_code, status.HTTP_200_OK)
        self.assertFalse(CallLog.objects.get(provider_call_id="cls-real-1").is_demo)

        # Operational APIs exclude mock calls and include only the real provider call.
        self.client.force_authenticate(user=self.admin)
        calls_res = self.client.get(reverse("calls:call-list"))
        self.assertEqual(calls_res.status_code, status.HTTP_200_OK)
        self.assertEqual(calls_res.data["count"], 1)
        self.assertEqual(calls_res.data["results"][0]["provider_call_id"], "cls-real-1")

        dash_res = self.client.get(reverse("common:dashboard-summary"))
        self.assertEqual(dash_res.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_res.data["total_calls"], 1)


