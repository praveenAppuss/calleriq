from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from apps.accounts.models import User, UserRole
from apps.leads.models import Lead, LeadStatus
from apps.pipelines.models import Pipeline, PipelineSourceType


class LeadAndPipelineModelTests(TestCase):
    def setUp(self) -> None:
        self.pipeline = Pipeline.objects.create(
            name="Webinar Intake",
            source_type=PipelineSourceType.WEBINAR,
        )
        self.rep = User.objects.create_user(
            email="rep@example.com",
            username="rep_one",
            password="Password!123",
            role=UserRole.SALES_REP,
        )

    def test_lead_normalizes_phone_number_on_save(self) -> None:
        lead = Lead.objects.create(
            full_name="Test Lead",
            phone_number="+1 (415) 555-0142",
            pipeline=self.pipeline,
            assigned_to=self.rep,
            status=LeadStatus.NEW,
        )
        self.assertEqual(lead.normalized_phone_number, "+14155550142")

    def test_duplicate_phone_different_format_rejected(self) -> None:
        Lead.objects.create(
            full_name="First Lead",
            phone_number="+91 98765 43210",
            pipeline=self.pipeline,
        )
        with self.assertRaises(ValidationError):
            Lead.objects.create(
                full_name="Duplicate Lead",
                phone_number="+919876543210",
                pipeline=self.pipeline,
            )

    def test_invalid_phone_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            Lead.objects.create(
                full_name="Invalid Phone Lead",
                phone_number="12345",
                pipeline=self.pipeline,
            )

    def test_pipeline_protected_when_leads_exist(self) -> None:
        Lead.objects.create(
            full_name="Protected Lead",
            phone_number="+442079460958",
            pipeline=self.pipeline,
        )
        with self.assertRaises(ProtectedError):
            self.pipeline.delete()
