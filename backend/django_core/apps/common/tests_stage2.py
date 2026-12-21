from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.calls.models import CallDirection, CallLog, CallStatus
from apps.leads.models import Lead, LeadStatus
from apps.pipelines.models import Pipeline, PipelineSourceType


class CRMApiIntegrationTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="api.rep@example.com",
            username="api_rep",
            password="Password!123",
            role=UserRole.SALES_REP,
        )
        self.pipeline = Pipeline.objects.create(
            name="Website Requests",
            source_type=PipelineSourceType.WEBSITE,
        )
        self.lead_new = Lead.objects.create(
            full_name="Alice Walker",
            phone_number="+14155550301",
            pipeline=self.pipeline,
            assigned_to=self.user,
            status=LeadStatus.NEW,
        )
        self.lead_qualified = Lead.objects.create(
            full_name="Bob Stone",
            phone_number="+919876500302",
            pipeline=self.pipeline,
            assigned_to=self.user,
            status=LeadStatus.QUALIFIED,
        )
        LeadActivity.objects.create(
            lead=self.lead_new,
            activity_type=ActivityType.NOTE,
            description="Initial inquiry received.",
            performed_by=self.user,
        )
        CallLog.objects.create(
            lead=self.lead_new,
            phone_number=self.lead_new.phone_number,
            representative=self.user,
            direction=CallDirection.INBOUND,
            status=CallStatus.COMPLETED,
            provider="demo",
            provider_call_id="api-call-1",
            started_at=timezone.now(),
            duration_seconds=90,
        )
        CallLog.objects.create(
            lead=None,
            phone_number="+442079460399",
            representative=None,
            direction=CallDirection.INBOUND,
            status=CallStatus.MISSED,
            provider="demo",
            provider_call_id="api-call-unknown",
            started_at=timezone.now(),
        )

    def test_business_endpoints_require_authentication(self) -> None:
        for url_name in ("leads:lead-list", "pipelines:pipeline-list", "calls:call-list"):
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 401)

    def test_leads_list_pagination_and_filtering(self) -> None:
        self.client.force_authenticate(user=self.user)
        resp = self.client.get(reverse("leads:lead-list"), {"status": "QUALIFIED", "page_size": 1})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["page_size"], 1)
        self.assertEqual(data["results"][0]["full_name"], "Bob Stone")

    def test_lead_detail_and_activities_endpoints(self) -> None:
        self.client.force_authenticate(user=self.user)
        detail = self.client.get(reverse("leads:lead-detail", kwargs={"id": self.lead_new.id}))
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["activity_count"], 1)
        self.assertEqual(detail.json()["call_count"], 1)

        acts = self.client.get(reverse("leads:lead-activities", kwargs={"id": self.lead_new.id}))
        self.assertEqual(acts.status_code, 200)
        self.assertEqual(acts.json()["count"], 1)

    def test_pipelines_endpoint_returns_lead_counts(self) -> None:
        self.client.force_authenticate(user=self.user)
        resp = self.client.get(reverse("pipelines:pipeline-list"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["results"][0]["lead_count"], 2)

    def test_calls_endpoint_filters_unknown_callers(self) -> None:
        # SALES_REP must not see unassigned unknown calls.
        self.client.force_authenticate(user=self.user)
        rep_resp = self.client.get(reverse("calls:call-list"), {"unknown_only": "true"})
        self.assertEqual(rep_resp.status_code, 200)
        self.assertEqual(rep_resp.json()["count"], 0)

        # MANAGER can monitor all calls including unassigned unknown callers.
        manager = User.objects.create_user(
            email="api.manager@example.com",
            username="api_manager",
            password="Password!123",
            role=UserRole.MANAGER,
        )
        self.client.force_authenticate(user=manager)
        resp = self.client.get(reverse("calls:call-list"), {"unknown_only": "true"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["count"], 1)
        self.assertTrue(data["results"][0]["is_unknown_caller"])

    def test_openapi_schema_endpoint_generates_successfully(self) -> None:
        self.client.force_authenticate(user=self.user)
        resp = self.client.get(reverse("schema"))
        self.assertEqual(resp.status_code, 200)


class SeedDemoDataCommandTests(TestCase):
    @override_settings(DEBUG=True)
    def test_seed_demo_data_is_idempotent(self) -> None:
        call_command("seed_demo_data")
        first_leads = Lead.objects.count()
        first_calls = CallLog.objects.count()
        self.assertGreaterEqual(first_leads, 20)

        call_command("seed_demo_data")
        self.assertEqual(Lead.objects.count(), first_leads)
        self.assertEqual(CallLog.objects.count(), first_calls)
