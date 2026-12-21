from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.calls.models import CallDirection, CallLog, CallStatus
from apps.leads.models import Lead
from apps.pipelines.models import Pipeline, PipelineSourceType


class CallLogAndActivityModelTests(TestCase):
    def setUp(self) -> None:
        self.pipeline = Pipeline.objects.create(
            name="Meta Ads Pipeline",
            source_type=PipelineSourceType.META_ADS,
        )
        self.rep = User.objects.create_user(
            email="caller@example.com",
            username="caller_rep",
            password="Password!123",
            role=UserRole.SALES_REP,
        )
        self.lead = Lead.objects.create(
            full_name="Known Lead",
            phone_number="+14155550188",
            pipeline=self.pipeline,
            assigned_to=self.rep,
        )
        self.now = timezone.now()

    def test_unknown_caller_without_lead_or_rep_allowed(self) -> None:
        call = CallLog.objects.create(
            lead=None,
            phone_number="+44 20 7946 0888",
            representative=None,
            direction=CallDirection.INBOUND,
            status=CallStatus.MISSED,
            provider="twilio",
            provider_call_id="CA-UNKNOWN-1",
            started_at=self.now,
        )
        self.assertIsNone(call.lead)
        self.assertIsNone(call.representative)
        self.assertEqual(call.normalized_phone_number, "+442079460888")

    def test_duplicate_provider_call_id_rejected(self) -> None:
        CallLog.objects.create(
            lead=self.lead,
            phone_number=self.lead.phone_number,
            representative=self.rep,
            direction=CallDirection.INBOUND,
            status=CallStatus.COMPLETED,
            provider="exotel",
            provider_call_id="EX-DUP-001",
            started_at=self.now,
            duration_seconds=60,
        )
        with self.assertRaises(ValidationError):
            CallLog.objects.create(
                lead=self.lead,
                phone_number=self.lead.phone_number,
                representative=self.rep,
                direction=CallDirection.INBOUND,
                status=CallStatus.COMPLETED,
                provider="exotel",
                provider_call_id="EX-DUP-001",
                started_at=self.now,
                duration_seconds=60,
            )

    def test_call_log_survives_lead_deletion(self) -> None:
        call = CallLog.objects.create(
            lead=self.lead,
            phone_number=self.lead.phone_number,
            representative=self.rep,
            direction=CallDirection.OUTBOUND,
            status=CallStatus.COMPLETED,
            provider="plivo",
            provider_call_id="PL-KEEP-001",
            started_at=self.now,
            duration_seconds=120,
        )
        self.lead.delete()
        call.refresh_from_db()
        self.assertIsNone(call.lead)
        self.assertEqual(call.duration_seconds, 120)

    def test_invalid_call_timestamps_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            CallLog.objects.create(
                phone_number="+14155550155",
                direction=CallDirection.INBOUND,
                status=CallStatus.ANSWERED,
                provider="twilio",
                provider_call_id="CA-BAD-TIME",
                started_at=self.now,
                answered_at=self.now - timedelta(seconds=30),
            )

    def test_activity_creation_linked_to_lead_and_user(self) -> None:
        activity = LeadActivity.objects.create(
            lead=self.lead,
            activity_type=ActivityType.CALL,
            description="Completed discovery call.",
            performed_by=self.rep,
        )
        self.assertEqual(activity.lead, self.lead)
        self.assertEqual(activity.performed_by, self.rep)
