from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.calls.models import CallDirection, CallLog, CallStatus
from apps.leads.models import Lead, LeadStatus
from apps.pipelines.models import Pipeline, PipelineSourceType


class Stage4LeadPipelineTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="s4.admin@example.com",
            username="s4_admin",
            password="StrongPassword!1",
            role=UserRole.ADMIN,
        )
        self.manager = User.objects.create_user(
            email="s4.manager@example.com",
            username="s4_manager",
            password="StrongPassword!1",
            role=UserRole.MANAGER,
        )
        self.rep1 = User.objects.create_user(
            email="s4.rep1@example.com",
            username="s4_rep1",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
        )
        self.rep2 = User.objects.create_user(
            email="s4.rep2@example.com",
            username="s4_rep2",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
        )
        self.pipeline1 = Pipeline.objects.create(
            name="Stage4 Webinar",
            source_type=PipelineSourceType.WEBINAR,
        )
        self.pipeline2 = Pipeline.objects.create(
            name="Stage4 Meta Ads",
            source_type=PipelineSourceType.META_ADS,
        )

    def test_lead_crud_auto_activities_and_soft_archive(self) -> None:
        self.client.force_authenticate(user=self.manager)
        create = self.client.post(
            reverse("leads:lead-list"),
            {
                "full_name": "Jordan Lee",
                "phone_number": "+1 (415) 555-0801",
                "email": "jordan@example.com",
                "location": "Austin, US",
                "pipeline": str(self.pipeline1.id),
                "assigned_to": str(self.rep1.id),
                "status": LeadStatus.NEW,
            },
            format="json",
        )
        self.assertEqual(create.status_code, 201)
        lead_id = create.json()["id"]
        self.assertEqual(create.json()["normalized_phone_number"], "+14155550801")

        # Duplicate with different format rejected
        dup = self.client.post(
            reverse("leads:lead-list"),
            {
                "full_name": "Duplicate Jordan",
                "phone_number": "+14155550801",
                "pipeline": str(self.pipeline1.id),
            },
            format="json",
        )
        self.assertEqual(dup.status_code, 400)

        # Update status and pipeline -> emits STATUS_CHANGE and PIPELINE_UPDATE
        patch = self.client.patch(
            reverse("leads:lead-detail", kwargs={"id": lead_id}),
            {"status": LeadStatus.QUALIFIED, "pipeline": str(self.pipeline2.id)},
            format="json",
        )
        self.assertEqual(patch.status_code, 200)
        types = set(
            LeadActivity.objects.filter(lead_id=lead_id).values_list("activity_type", flat=True)
        )
        self.assertTrue({ActivityType.NOTE, ActivityType.ASSIGNMENT, ActivityType.STATUS_CHANGE, ActivityType.PIPELINE_UPDATE}.issubset(types))

        # Attach a CallLog and soft-archive lead -> call history preserved
        call = CallLog.objects.create(
            lead_id=lead_id,
            phone_number="+14155550801",
            representative=self.rep1,
            direction=CallDirection.INBOUND,
            status=CallStatus.COMPLETED,
            provider="demo",
            provider_call_id="s4-archive-call-1",
            started_at=timezone.now(),
            duration_seconds=60,
        )
        deleted = self.client.delete(reverse("leads:lead-detail", kwargs={"id": lead_id}))
        self.assertEqual(deleted.status_code, 200)
        self.assertTrue(Lead.objects.get(id=lead_id).is_archived)
        self.assertEqual(CallLog.objects.get(id=call.id).lead_id, Lead.objects.get(id=lead_id).id)

        # Archived lead hidden from default list
        listing = self.client.get(reverse("leads:lead-list"))
        self.assertEqual(listing.json()["count"], 0)

    def test_phone_lookup_matched_unknown_invalid_and_rbac(self) -> None:
        lead = Lead.objects.create(
            full_name="Lookup Target",
            phone_number="+91 98765 43210",
            pipeline=self.pipeline1,
            assigned_to=self.rep2,
        )
        self.client.force_authenticate(user=self.manager)
        matched = self.client.get(reverse("leads:lead-lookup"), {"phone": "+91-98765-43210"})
        self.assertEqual(matched.status_code, 200)
        self.assertTrue(matched.json()["matched"])
        self.assertEqual(matched.json()["lead"]["id"], str(lead.id))

        missing = self.client.get(reverse("leads:lead-lookup"), {"phone": "+442079460999"})
        self.assertEqual(missing.status_code, 404)
        self.assertTrue(missing.json()["is_new_caller"])

        invalid = self.client.get(reverse("leads:lead-lookup"), {"phone": "abc"})
        self.assertEqual(invalid.status_code, 400)

        # Cross-rep lookup denied
        self.client.force_authenticate(user=self.rep1)
        forbidden = self.client.get(reverse("leads:lead-lookup"), {"phone": "+919876543210"})
        self.assertEqual(forbidden.status_code, 403)

    def test_lead_assignment_and_activity_creation(self) -> None:
        lead = Lead.objects.create(
            full_name="Assign Target",
            phone_number="+14155550855",
            pipeline=self.pipeline1,
            assigned_to=self.rep1,
        )
        self.client.force_authenticate(user=self.rep1)
        denied = self.client.post(
            reverse("leads:lead-assign", kwargs={"id": lead.id}),
            {"assigned_to": str(self.rep2.id)},
            format="json",
        )
        self.assertEqual(denied.status_code, 403)

        self.client.force_authenticate(user=self.manager)
        assigned = self.client.post(
            reverse("leads:lead-assign", kwargs={"id": lead.id}),
            {"assigned_to": str(self.rep2.id)},
            format="json",
        )
        self.assertEqual(assigned.status_code, 200)
        self.assertEqual(assigned.json()["assigned_to"]["id"], str(self.rep2.id))
        self.assertTrue(
            LeadActivity.objects.filter(lead=lead, activity_type=ActivityType.ASSIGNMENT).exists()
        )

        # rep2 (now owner) can add NOTE activity; rep1 cannot
        self.client.force_authenticate(user=self.rep2)
        act = self.client.post(
            reverse("leads:lead-activities", kwargs={"id": lead.id}),
            {"activity_type": "NOTE", "description": "Spoke with prospect."},
            format="json",
        )
        self.assertEqual(act.status_code, 201)

        self.client.force_authenticate(user=self.rep1)
        act_denied = self.client.post(
            reverse("leads:lead-activities", kwargs={"id": lead.id}),
            {"activity_type": "NOTE", "description": "Unauthorized note."},
            format="json",
        )
        self.assertEqual(act_denied.status_code, 403)

    def test_pipeline_crud_safe_deactivation_and_permissions(self) -> None:
        self.client.force_authenticate(user=self.rep1)
        denied = self.client.post(
            reverse("pipelines:pipeline-list"),
            {"name": "Rep Pipeline", "source_type": "OTHER"},
            format="json",
        )
        self.assertEqual(denied.status_code, 403)

        self.client.force_authenticate(user=self.admin)
        created = self.client.post(
            reverse("pipelines:pipeline-list"),
            {"name": "Stage4 Referral", "source_type": "REFERRAL"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        pid = created.json()["id"]

        # Pipeline with lead is deactivated instead of deleted
        Lead.objects.create(
            full_name="Keep Pipeline Lead",
            phone_number="+14155550899",
            pipeline_id=pid,
        )
        delete_resp = self.client.delete(reverse("pipelines:pipeline-detail", kwargs={"id": pid}))
        self.assertEqual(delete_resp.status_code, 200)
        self.assertFalse(Pipeline.objects.get(id=pid).is_active)

    def test_dashboard_summary_is_role_scoped(self) -> None:
        Lead.objects.create(full_name="L1", phone_number="+14155550811", pipeline=self.pipeline1, assigned_to=self.rep1)
        Lead.objects.create(full_name="L2", phone_number="+14155550812", pipeline=self.pipeline1, assigned_to=self.rep2)

        self.client.force_authenticate(user=self.rep1)
        rep_summary = self.client.get(reverse("common:dashboard-summary"))
        self.assertEqual(rep_summary.status_code, 200)
        self.assertEqual(rep_summary.json()["total_leads"], 1)

        self.client.force_authenticate(user=self.manager)
        mgr_summary = self.client.get(reverse("common:dashboard-summary"))
        self.assertEqual(mgr_summary.status_code, 200)
        self.assertEqual(mgr_summary.json()["total_leads"], 2)
