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
