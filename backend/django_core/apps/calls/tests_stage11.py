"""Stage 11 regression tests: screen-pop details and Create Lead from unknown caller."""

from __future__ import annotations

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.calls.models import CallDirection, CallLog, CallStatus
from apps.leads.models import Lead
from apps.pipelines.models import Pipeline, PipelineSourceType


class Stage11SalesConsoleTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="s11.admin@example.com",
            username="s11_admin",
            password="StrongPassword!1",
            role=UserRole.ADMIN,
        )
        self.rep1 = User.objects.create_user(
            email="s11.rep1@example.com",
            username="s11_rep1",
            password="StrongPassword!1",
            first_name="Rahul",
            last_name="One",
            role=UserRole.SALES_REP,
            is_available=True,
        )
        self.rep2 = User.objects.create_user(
            email="s11.rep2@example.com",
            username="s11_rep2",
            password="StrongPassword!1",
            first_name="Priya",
            last_name="Two",
            role=UserRole.SALES_REP,
            is_available=True,
        )
        self.pipeline = Pipeline.objects.create(
            name="Stage 11 Webinar",
            source_type=PipelineSourceType.WEBINAR,
            is_active=True,
        )
        self.known_lead = Lead.objects.create(
            full_name="Existing Customer S11",
            phone_number="+919876511001",
            location="Kochi, IN",
            pipeline=self.pipeline,
            assigned_to=self.rep1,
            notes="Asked about weekend cohort fees.",
        )
        now = timezone.now()
        LeadActivity.objects.create(
            lead=self.known_lead,
            activity_type=ActivityType.PIPELINE_UPDATE,
            description="Registered for Weekend Webinar.",
            performed_by=self.rep1,
        )
        CallLog.objects.create(
            lead=self.known_lead,
            phone_number=self.known_lead.phone_number,
            representative=self.rep1,
            handled_by=self.rep1,
            direction=CallDirection.INBOUND,
            status=CallStatus.COMPLETED,
            provider="twilio",
            provider_call_id="s11-hist-in-1",
            started_at=now,
            duration_seconds=120,
        )
        CallLog.objects.create(
            lead=self.known_lead,
            phone_number=self.known_lead.phone_number,
            representative=self.rep2,
            handled_by=self.rep2,
            direction=CallDirection.OUTBOUND,
            status=CallStatus.COMPLETED,
            provider="twilio",
            provider_call_id="s11-hist-out-1",
            started_at=now,
            duration_seconds=90,
        )

    def test_existing_customer_screen_pop_includes_full_context(self) -> None:
        self.client.force_authenticate(user=self.rep1)
        res = self.client.get(
            reverse("calls:screen-pop-lookup"),
            {"phone": self.known_lead.phone_number},
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()
        self.assertEqual(data["caller_type"], "KNOWN_LEAD")
        self.assertEqual(data["caller_name"], "Existing Customer S11")
        self.assertEqual(data["phone_number"], "+919876511001")
        self.assertEqual(data["location"], "Kochi, IN")
        self.assertEqual(data["pipeline_name"], "Stage 11 Webinar")
        self.assertEqual(data["pipeline_source"], "WEBINAR")
        self.assertEqual(data["notes"], "Asked about weekend cohort fees.")
        self.assertEqual(data["incoming_call_count"], 1)
        self.assertEqual(data["outgoing_call_count"], 1)
        self.assertEqual(data["previous_incoming_handlers"], ["Rahul One"])
        self.assertEqual(data["previous_outgoing_handlers"], ["Priya Two"])
        self.assertIn("Rahul One", data["previous_handlers"])
        self.assertIn("Priya Two", data["previous_handlers"])
        self.assertEqual(len(data["recent_activities"]), 1)
        self.assertEqual(data["recent_activities"][0]["activity_type"], "PIPELINE_UPDATE")
        self.assertEqual(data["recent_activities"][0]["description"], "Registered for Weekend Webinar.")
        self.assertEqual(data["recent_activities"][0]["performed_by_name"], "Rahul One")

    def test_unknown_caller_returns_new_caller_without_creating_lead(self) -> None:
        initial_leads = Lead.objects.count()
        self.client.force_authenticate(user=self.rep1)
        res = self.client.get(
            reverse("calls:screen-pop-lookup"),
            {"phone": "+14155551199"},
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json()["caller_type"], "NEW_CALLER")
        self.assertFalse(res.json()["matched"])
        self.assertIsNone(res.json()["lead_id"])
        self.assertEqual(Lead.objects.count(), initial_leads)

    def test_create_lead_from_unknown_call_links_call_and_prevents_duplicates(self) -> None:
        call = CallLog.objects.create(
            lead=None,
            phone_number="+14155551188",
            representative=self.rep1,
            handled_by=self.rep1,
            offered_to_ids=[str(self.rep1.id)],
            direction=CallDirection.INBOUND,
            status=CallStatus.ANSWERED,
            provider="twilio",
            provider_call_id="s11-unknown-call-1",
            started_at=timezone.now(),
            is_demo=False,
        )

        # Unauthenticated rejected
        unauth = self.client.post(
            reverse("calls:call-create-lead", kwargs={"id": call.id}),
            {"full_name": "Anon", "pipeline": str(self.pipeline.id)},
            format="json",
        )
        self.assertEqual(unauth.status_code, status.HTTP_401_UNAUTHORIZED)

        # Unrelated sales rep cannot create lead for another rep's call
        self.client.force_authenticate(user=self.rep2)
        forbidden = self.client.post(
            reverse("calls:call-create-lead", kwargs={"id": call.id}),
            {"full_name": "Unauthorized Attempt", "pipeline": str(self.pipeline.id)},
            format="json",
        )
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # Authorized rep creates lead; spoofed phone must be ignored.
        self.client.force_authenticate(user=self.rep1)
        res = self.client.post(
            reverse("calls:call-create-lead", kwargs={"id": call.id}),
            {
                "full_name": "New Caller Priya",
                "phone_number": "+19999999999",
                "pipeline": str(self.pipeline.id),
                "location": "Bengaluru, IN",
                "father_name": "Ramesh Kumar",
                "mother_name": "Latha Kumar",
                "notes": "Requested fee details during incoming call.",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.json()["phone_number"], "+14155551188")
        self.assertFalse(res.json()["is_demo"])
        self.assertEqual(res.json()["screen_pop"]["caller_type"], "KNOWN_LEAD")
        self.assertEqual(res.json()["screen_pop"]["caller_name"], "New Caller Priya")

        # Existing CallLog linked in place (zero duplicate CallLogs created).
        self.assertEqual(CallLog.objects.filter(provider_call_id="s11-unknown-call-1").count(), 1)
        call.refresh_from_db()
        lead = Lead.objects.get(normalized_phone_number="+14155551188")
        self.assertEqual(call.lead_id, lead.id)
        self.assertEqual(lead.assigned_to_id, self.rep1.id)
        self.assertEqual(lead.father_name, "Ramesh Kumar")
        self.assertEqual(lead.mother_name, "Latha Kumar")
        self.assertTrue(
            LeadActivity.objects.filter(lead=lead, activity_type=ActivityType.NOTE).exists()
        )

        # Second create-lead attempt on same call returns 409 Conflict.
        dup_call = self.client.post(
            reverse("calls:call-create-lead", kwargs={"id": call.id}),
            {"full_name": "Duplicate Attempt", "pipeline": str(self.pipeline.id)},
            format="json",
        )
        self.assertEqual(dup_call.status_code, status.HTTP_409_CONFLICT)

    def test_create_lead_prevents_duplicate_phone_across_calls(self) -> None:
        call = CallLog.objects.create(
            lead=None,
            phone_number=self.known_lead.phone_number,
            representative=self.rep1,
            offered_to_ids=[str(self.rep1.id)],
            direction=CallDirection.INBOUND,
            status=CallStatus.RINGING,
            provider="mock",
            provider_call_id="s11-dup-phone-call",
            started_at=timezone.now(),
            is_demo=True,
        )
        self.client.force_authenticate(user=self.rep1)
        res = self.client.post(
            reverse("calls:call-create-lead", kwargs={"id": call.id}),
            {"full_name": "Should Fail Dup", "pipeline": str(self.pipeline.id)},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
