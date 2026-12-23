"""Safe, repeatable management command to seed realistic CallerIQ demo enquiries."""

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
    ("[DEMO] Career Seminars", PipelineSourceType.SEMINAR, "Enquiries captured during regional career seminars."),
]

# Original 22 synthetic demo leads (preserved untouched for repeatability).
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

# Deterministic name/location pools for 50 additional fictional enquiries (total: 72).
_FIRST_NAMES = [
    "Aarav", "Bhavna", "Chirag", "Deepika", "Eshan", "Farah", "Gaurav", "Hema", "Ishaan", "Jyoti",
    "Karan", "Lavanya", "Manish", "Neha", "Omkar", "Pooja", "Qadir", "Rashmi", "Siddharth", "Tanvi",
    "Uday", "Varsha", "Yash", "Zoya", "Akhil",
]
_LAST_NAMES = [
    "Menon", "Pillai", "Nair", "Iyer", "Rao", "Verma", "Sharma", "Patel", "Kulkarni", "Joshi",
    "Reddy", "Desai", "Kapoor", "Bhat", "Das", "Gupta", "Hegde", "Jain", "Kamat", "Nambiar",
]
_LOCATIONS = [
    "Kochi, IN", "Bengaluru, IN", "Chennai, IN", "Hyderabad, IN", "Mumbai, IN",
    "Pune, IN", "Coimbatore, IN", "Thiruvananthapuram, IN", "Mysuru, IN", "Mangaluru, IN",
]
_FATHER_FIRST = ["Ramesh", "Suresh", "Mahesh", "Rajesh", "Prakash", "Mohan", "Anil", "Vijay", "Harish", "Dinesh"]
_MOTHER_FIRST = ["Latha", "Kavitha", "Sunita", "Meenakshi", "Aarti", "Rekha", "Geetha", "Radha", "Usha", "Shoba"]
_ENQUIRY_TOPICS = [
    "Requested syllabus and fee structure for Data Science program.",
    "Attended live session; asked about weekend batch timings.",
    "Enquired about scholarship eligibility and placement assistance.",
    "Callback requested after discussing course options with parents.",
    "Interested in Full-Stack Engineering cohort starting next month.",
]
_STATUS_CYCLE = [
    LeadStatus.NEW,
    LeadStatus.CONTACTED,
    LeadStatus.QUALIFIED,
    LeadStatus.CONVERTED,
    LeadStatus.LOST,
]


def _build_extended_demo_leads() -> list[tuple[str, str, str, str, str, str, str, str, int]]:
    rows = []
    for i in range(50):
        seq = 23 + i
        first = _FIRST_NAMES[i % len(_FIRST_NAMES)]
        last = _LAST_NAMES[(i * 3 + 1) % len(_LAST_NAMES)]
        full_name = f"{first} {last}"
        phone = f"+919876500{300 + i}"
        email = f"{first.lower()}.{last.lower()}.{seq}@example.com"
        location = _LOCATIONS[i % len(_LOCATIONS)]
        father = f"{_FATHER_FIRST[i % len(_FATHER_FIRST)]} {last}"
        mother = f"{_MOTHER_FIRST[(i * 2) % len(_MOTHER_FIRST)]} {last}"
        status = _STATUS_CYCLE[i % len(_STATUS_CYCLE)]
        topic = _ENQUIRY_TOPICS[i % len(_ENQUIRY_TOPICS)]
        days_ago = (i % 45) + 1
        rows.append((full_name, phone, email, location, father, mother, status, topic, days_ago))
    return rows


class Command(BaseCommand):
    help = "Seeds realistic, clearly marked dummy enquiries and call logs (is_demo=True)."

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

            # Seed 50 additional realistic fictional enquiries (total 72 demo enquiries).
            for idx, (full_name, phone, email, location, father, mother, status, topic, days_ago) in enumerate(
                _build_extended_demo_leads()
            ):
                pipeline = pipelines[idx % len(pipelines)]
                assignee = reps[idx % len(reps)]
                enquiry_date = now - timedelta(days=days_ago)
                lead, created = Lead.objects.get_or_create(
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
                        "notes": f"[DEMO] Enquiry ({enquiry_date.date().isoformat()}): {topic}",
                        "is_demo": True,
                    },
                )
                if created:
                    Lead.objects.filter(pk=lead.pk).update(created_at=enquiry_date)
                elif not lead.is_demo:
                    lead.is_demo = True
                    lead.save(update_fields=["is_demo"])
                leads.append(lead)

                LeadActivity.objects.get_or_create(
                    lead=lead,
                    activity_type=ActivityType.NOTE,
                    description=f"[DEMO] Enquiry received via {pipeline.source_type}: {topic}",
                    defaults={"performed_by": users[UserRole.MANAGER]},
                )

            # Original 10 sample call logs (preserved).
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
                        "handled_by": rep if call_status in {CallStatus.ANSWERED, CallStatus.COMPLETED} else None,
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

            # Historical incoming & outgoing calls for the 50 extended dummy enquiries (2 per lead = 100 calls).
            for idx, lead in enumerate(leads[22:]):
                rep_in = reps[idx % len(reps)]
                rep_out = reps[(idx + 1) % len(reps)]
                in_started = now - timedelta(days=(idx % 30) + 1, hours=2)
                out_started = in_started + timedelta(hours=5)

                in_status = CallStatus.COMPLETED if idx % 4 != 0 else CallStatus.MISSED
                in_dur = (90 + (idx * 17) % 240) if in_status == CallStatus.COMPLETED else None
                CallLog.objects.get_or_create(
                    provider="demo",
                    provider_call_id=f"demo_ext_in_{idx + 23:03d}",
                    defaults={
                        "lead": lead,
                        "phone_number": lead.phone_number,
                        "representative": rep_in,
                        "handled_by": rep_in if in_dur is not None else None,
                        "direction": CallDirection.INBOUND,
                        "status": in_status,
                        "started_at": in_started,
                        "answered_at": in_started + timedelta(seconds=10) if in_dur is not None else None,
                        "ended_at": in_started + timedelta(seconds=10 + in_dur) if in_dur is not None else None,
                        "duration_seconds": in_dur,
                        "is_demo": True,
                    },
                )

                out_dur = 120 + (idx * 13) % 210
                CallLog.objects.get_or_create(
                    provider="demo",
                    provider_call_id=f"demo_ext_out_{idx + 23:03d}",
                    defaults={
                        "lead": lead,
                        "phone_number": lead.phone_number,
                        "representative": rep_out,
                        "handled_by": rep_out,
                        "direction": CallDirection.OUTBOUND,
                        "status": CallStatus.COMPLETED,
                        "started_at": out_started,
                        "answered_at": out_started + timedelta(seconds=8),
                        "ended_at": out_started + timedelta(seconds=8 + out_dur),
                        "duration_seconds": out_dur,
                        "is_demo": True,
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo data seeded cleanly: {User.objects.filter(email__endswith='@example.com').count()} users, "
                f"{Pipeline.objects.filter(is_demo=True).count()} pipelines, "
                f"{Lead.objects.filter(is_demo=True).count()} leads, "
                f"{CallLog.objects.filter(provider='demo', is_demo=True).count()} demo call logs."
            )
        )
