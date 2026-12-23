"""Safe, repeatable management command to seed clearly marked CallerIQ demo data."""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.calls.models import CallDirection, CallLog, CallStatus
from apps.leads.models import Lead, LeadStatus
from apps.pipelines.models import Pipeline, PipelineSourceType

DEMO_USERS = [
    ("demo.admin@example.com", "demo_admin", "Asha", "Verma", UserRole.ADMIN, "+14155550100"),
    ("demo.manager@example.com", "demo_manager", "Vikram", "Rao", UserRole.MANAGER, "+14155550101"),
    ("demo.rep1@example.com", "demo_rep1", "Rahul", "Menon", UserRole.SALES_REP, "+14155550102"),
    ("demo.rep2@example.com", "demo_rep2", "Priya", "Sharma", UserRole.SALES_REP, "+14155550103"),
    ("demo.rep3@example.com", "demo_rep3", "Arjun", "Patel", UserRole.SALES_REP, "+442079460104"),
]

DEMO_PIPELINES = [
    ("[DEMO] Webinar Signups", PipelineSourceType.WEBINAR, "Leads registered via monthly product webinars."),
    ("[DEMO] Meta Lead Ads", PipelineSourceType.META_ADS, "Inbound leads from paid social campaigns."),
    ("[DEMO] Campus Outreach", PipelineSourceType.COLLEGE_DATA, "Leads sourced from university seminars and events."),
    ("[DEMO] Partner Referrals", PipelineSourceType.REFERRAL, "Warm referrals from existing customers and partners."),
    ("[DEMO] Website Inbound", PipelineSourceType.WEBSITE, "Direct demo requests submitted on the website."),
]

# 22 synthetic demo leads covering international phone formats and all statuses.
DEMO_LEADS = [
    ("Demo Lead 01 - Ananya Nair", "+919876500101", "ananya.demo01@example.com", "Kochi, IN", "Suresh Nair", "Latha Nair", LeadStatus.NEW),
    ("Demo Lead 02 - David Alvarez", "+14155550202", "david.demo02@example.com", "San Francisco, US", "Carlos Alvarez", "Elena Alvarez", LeadStatus.CONTACTED),
    ("Demo Lead 03 - Meera Krishnan", "+919876500103", "meera.demo03@example.com", "Bengaluru, IN", "Ramesh Krishnan", "Kavitha Krishnan", LeadStatus.QUALIFIED),
    ("Demo Lead 04 - Hannah Brooks", "+442079460204", "hannah.demo04@example.com", "London, UK", "Thomas Brooks", "Claire Brooks", LeadStatus.CONVERTED),
    ("Demo Lead 05 - Kevin Park", "+12125550205", "kevin.demo05@example.com", "New York, US", "Min-Jun Park", "Ji-Yeon Park", LeadStatus.LOST),
    ("Demo Lead 06 - Riya Kapoor", "+919876500106", "riya.demo06@example.com", "Mumbai, IN", "Rajesh Kapoor", "Sunita Kapoor", LeadStatus.NEW),
    ("Demo Lead 07 - Liam O'Connor", "+35316540207", "liam.demo07@example.com", "Dublin, IE", "Patrick O'Connor", "Niamh O'Connor", LeadStatus.CONTACTED),
    ("Demo Lead 08 - Sofia Rossi", "+390212345208", "sofia.demo08@example.com", "Milan, IT", "Marco Rossi", "Giulia Rossi", LeadStatus.QUALIFIED),
    ("Demo Lead 09 - Arjun Iyer", "+919876500109", "arjun.demo09@example.com", "Chennai, IN", "Venkat Iyer", "Padma Iyer", LeadStatus.NEW),
    ("Demo Lead 10 - Emma Weber", "+493012345210", "emma.demo10@example.com", "Berlin, DE", "Lukas Weber", "Anna Weber", LeadStatus.CONVERTED),
    ("Demo Lead 11 - Noah Bennett", "+13105550211", "noah.demo11@example.com", "Los Angeles, US", "Daniel Bennett", "Rachel Bennett", LeadStatus.CONTACTED),
    ("Demo Lead 12 - Sneha Kulkarni", "+919876500112", "sneha.demo12@example.com", "Pune, IN", "Prakash Kulkarni", "Aarti Kulkarni", LeadStatus.QUALIFIED),
    ("Demo Lead 13 - Omar Hassan", "+971501230213", "omar.demo13@example.com", "Dubai, AE", "Tariq Hassan", "Fatima Hassan", LeadStatus.NEW),
    ("Demo Lead 14 - Chloe Martin", "+33142680214", "chloe.demo14@example.com", "Paris, FR", "Pierre Martin", "Marie Martin", LeadStatus.LOST),
    ("Demo Lead 15 - Rohan Desai", "+919876500115", "rohan.demo15@example.com", "Ahmedabad, IN", "Nitin Desai", "Bhavna Desai", LeadStatus.CONTACTED),
    ("Demo Lead 16 - Grace Kim", "+61293740216", "grace.demo16@example.com", "Sydney, AU", "Joseph Kim", "Sarah Kim", LeadStatus.QUALIFIED),
    ("Demo Lead 17 - Karthik Reddy", "+919876500117", "karthik.demo17@example.com", "Hyderabad, IN", "Srinivas Reddy", "Laxmi Reddy", LeadStatus.CONVERTED),
    ("Demo Lead 18 - Lucas Silva", "+5511987650218", "lucas.demo18@example.com", "Sao Paulo, BR", "Andre Silva", "Camila Silva", LeadStatus.NEW),
    ("Demo Lead 19 - Nisha Thomas", "+919876500119", "nisha.demo19@example.com", "Thiruvananthapuram, IN", "George Thomas", "Mary Thomas", LeadStatus.CONTACTED),
    ("Demo Lead 20 - Ethan Wright", "+16475550220", "ethan.demo20@example.com", "Toronto, CA", "Peter Wright", "Laura Wright", LeadStatus.QUALIFIED),
    ("Demo Lead 21 - Divya Joshi", "+919876500121", "divya.demo21@example.com", "Jaipur, IN", "Mahesh Joshi", "Rekha Joshi", LeadStatus.NEW),
    ("Demo Lead 22 - Ben Carter", "+441614960222", "ben.demo22@example.com", "Manchester, UK", "James Carter", "Sophie Carter", LeadStatus.CONVERTED),
]


class Command(BaseCommand):
    help = "Seeds clearly marked, repeatable demo data for CallerIQ local development."

    def handle(self, *args, **options) -> None:
        if not settings.DEBUG:
            raise CommandError(
                "Refusing to seed demo data when DEBUG is False (production safeguard)."
            )

        now = timezone.now()
        with transaction.atomic():
            users = {}
            reps = []
            for email, username, first_name, last_name, role, phone in DEMO_USERS:
                user, created = User.objects.get_or_create(
                    email=email,
                    defaults={
                        "username": username,
                        "first_name": first_name,
                        "last_name": last_name,
                        "role": role,
                        "phone_number": phone,
                        "is_active": True,
                    },
                )
                if created:
                    user.set_password("DemoPass!2026")
                    user.save(update_fields=["password"])
                users[role if role != UserRole.SALES_REP else username] = user
                if role == UserRole.SALES_REP:
                    reps.append(user)

            pipelines = []
            for name, source_type, description in DEMO_PIPELINES:
                pipeline, _ = Pipeline.objects.get_or_create(
                    name=name,
                    defaults={
                        "source_type": source_type,
                        "description": description,
                        "is_active": True,
                        "is_demo": True,
                    },
                )
                if not pipeline.is_demo:
                    pipeline.is_demo = True
                    pipeline.save(update_fields=["is_demo"])
                pipelines.append(pipeline)

            leads = []
            for idx, (full_name, phone, email, location, father, mother, status) in enumerate(DEMO_LEADS):
                pipeline = pipelines[idx % len(pipelines)]
                assignee = reps[idx % len(reps)]
                lead, _ = Lead.objects.get_or_create(
                    normalized_phone_number=phone,
                    defaults={
                        "full_name": full_name,
                        "phone_number": phone,
                        "email": email,
                        "location": location,
                        "father_name": father,
                        "mother_name": mother,
                        "pipeline": pipeline,
                        "assigned_to": assignee,
                        "status": status,
                        "notes": "[DEMO] Synthetic record created by seed_demo_data.",
                        "is_demo": True,
                    },
                )
                if not lead.is_demo:
                    lead.is_demo = True
                    lead.save(update_fields=["is_demo"])
                leads.append(lead)

                # Repeatable activities per lead (check existence by description marker).
                LeadActivity.objects.get_or_create(
                    lead=lead,
                    activity_type=ActivityType.PIPELINE_UPDATE,
                    description=f"[DEMO] Added to pipeline '{pipeline.name}'.",
                    defaults={"performed_by": users[UserRole.MANAGER]},
                )
                LeadActivity.objects.get_or_create(
                    lead=lead,
                    activity_type=ActivityType.ASSIGNMENT,
                    description=f"[DEMO] Assigned to {assignee.full_name}.",
                    defaults={"performed_by": users[UserRole.MANAGER]},
                )
                if status != LeadStatus.NEW:
                    LeadActivity.objects.get_or_create(
                        lead=lead,
                        activity_type=ActivityType.STATUS_CHANGE,
                        description=f"[DEMO] Status updated to {status}.",
                        defaults={"performed_by": assignee},
                    )

            # Sample call logs — known leads (inbound & outbound) + unknown callers.
            demo_calls = [
                (leads[0], leads[0].phone_number, reps[0], CallDirection.INBOUND, CallStatus.COMPLETED, "demo_evt_001", 245),
                (leads[1], leads[1].phone_number, reps[1], CallDirection.OUTBOUND, CallStatus.ANSWERED, "demo_evt_002", 180),
                (leads[2], leads[2].phone_number, reps[2], CallDirection.INBOUND, CallStatus.MISSED, "demo_evt_003", None),
                (leads[3], leads[3].phone_number, reps[0], CallDirection.OUTBOUND, CallStatus.COMPLETED, "demo_evt_004", 390),
                (leads[4], leads[4].phone_number, reps[1], CallDirection.INBOUND, CallStatus.BUSY, "demo_evt_005", None),
                (leads[5], leads[5].phone_number, reps[2], CallDirection.OUTBOUND, CallStatus.FAILED, "demo_evt_006", None),
                (leads[6], leads[6].phone_number, reps[0], CallDirection.INBOUND, CallStatus.COMPLETED, "demo_evt_007", 152),
                (None, "+14155550991", None, CallDirection.INBOUND, CallStatus.MISSED, "demo_evt_unknown_001", None),
                (None, "+442079460992", reps[1], CallDirection.INBOUND, CallStatus.COMPLETED, "demo_evt_unknown_002", 95),
                (None, "+919876500993", None, CallDirection.INBOUND, CallStatus.CANCELLED, "demo_evt_unknown_003", None),
            ]

            for idx, (lead, phone, rep, direction, call_status, call_id, duration) in enumerate(demo_calls):
                started = now - timedelta(hours=(idx + 1) * 3)
                answered = started + timedelta(seconds=12) if duration is not None else None
                ended = answered + timedelta(seconds=duration) if answered and duration is not None else None
                call_obj, _ = CallLog.objects.get_or_create(
                    provider="demo",
                    provider_call_id=call_id,
                    defaults={
                        "lead": lead,
                        "phone_number": phone,
                        "representative": rep,
                        "direction": direction,
                        "status": call_status,
                        "started_at": started,
                        "answered_at": answered,
                        "ended_at": ended,
                        "duration_seconds": duration,
                        "is_demo": True,
                    },
                )
                if not call_obj.is_demo:
                    call_obj.is_demo = True
                    call_obj.save(update_fields=["is_demo"])

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data seeded cleanly: {User.objects.filter(email__endswith='@example.com').count()} users, "
                f"{Pipeline.objects.filter(name__startswith='[DEMO]').count()} pipelines, "
                f"{Lead.objects.filter(full_name__startswith='Demo Lead').count()} leads, "
                f"{CallLog.objects.filter(provider='demo').count()} demo call logs."
            )
        )
