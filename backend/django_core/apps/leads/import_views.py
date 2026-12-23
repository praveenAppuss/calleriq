"""Admin-only CSV lead validation (preview) and transactional import endpoints."""

from __future__ import annotations

import csv
import io
from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User, UserRole
from apps.accounts.permissions import IsAdmin
from apps.activities.models import ActivityType, LeadActivity
from apps.common.services import normalize_phone_number
from apps.pipelines.models import Pipeline

from .models import Lead, LeadStatus

HEADER_ALIASES = {
    "name": "full_name",
    "full name": "full_name",
    "full_name": "full_name",
    "phone": "phone_number",
    "phone number": "phone_number",
    "phone_number": "phone_number",
    "email": "email",
    "location": "location",
    "father": "father_name",
    "father name": "father_name",
    "fathers name": "father_name",
    "father's name": "father_name",
    "father_name": "father_name",
    "mother": "mother_name",
    "mother name": "mother_name",
    "mothers name": "mother_name",
    "mother's name": "mother_name",
    "mother_name": "mother_name",
    "pipeline": "pipeline",
    "source": "pipeline",
    "pipeline/source": "pipeline",
    "assigned_to": "assigned_to",
    "assigned representative": "assigned_to",
    "representative": "assigned_to",
    "rep": "assigned_to",
    "status": "status",
    "notes": "notes",
}


class CSVUploadSerializer(serializers.Serializer):
    file = serializers.FileField()


def _parse_and_validate_csv(uploaded_file) -> dict[str, Any]:
    try:
        raw = uploaded_file.read().decode("utf-8-sig")
    except Exception as exc:
        raise ValueError("Unable to read CSV file as UTF-8.") from exc

    reader = csv.DictReader(io.StringIO(raw))
    if not reader.fieldnames:
        raise ValueError("CSV file is empty or missing headers.")

    col_map = {}
    for col in reader.fieldnames:
        key = col.strip().lower()
        if key in HEADER_ALIASES:
            col_map[col] = HEADER_ALIASES[key]

    pipelines_by_name = {
        p.name.strip().lower(): p for p in Pipeline.objects.all()
    }
    pipelines_by_source: dict[str, Pipeline] = {}
    for p in Pipeline.objects.filter(is_active=True):
        pipelines_by_source.setdefault(p.source_type.strip().lower(), p)

    reps_by_email = {
        u.email.strip().lower(): u
        for u in User.objects.filter(is_active=True, role=UserRole.SALES_REP)
    }
    existing_phones = set(Lead.objects.values_list("normalized_phone_number", flat=True))
    seen_in_file: set[str] = set()
    valid_statuses = set(LeadStatus.values)

    valid_rows: list[dict[str, Any]] = []
    skipped_rows: list[dict[str, Any]] = []
    error_rows: list[dict[str, Any]] = []

    for row_num, raw_row in enumerate(reader, start=2):
        row: dict[str, str] = {}
        for orig_col, val in raw_row.items():
            if orig_col in col_map and val is not None:
                row[col_map[orig_col]] = val.strip()

        full_name = row.get("full_name", "")
        raw_phone = row.get("phone_number", "")
        pipeline_val = row.get("pipeline", "")
        rep_val = row.get("assigned_to", "")
        lead_status = (row.get("status") or LeadStatus.NEW).upper()

        row_errors = []
        if not full_name:
            row_errors.append("Name is required.")

        normalized_phone = None
        if not raw_phone:
            row_errors.append("Phone number is required.")
        else:
            try:
                normalized_phone = normalize_phone_number(raw_phone)
            except DjangoValidationError as exc:
                row_errors.append(exc.messages[0])

        pipeline_obj = None
        if not pipeline_val:
            row_errors.append("Pipeline/source is required.")
        else:
            key = pipeline_val.strip().lower()
            pipeline_obj = pipelines_by_name.get(key) or pipelines_by_source.get(key)
            if pipeline_obj is None:
                row_errors.append(f"Pipeline '{pipeline_val}' does not exist in database.")

        assigned_rep = None
        if rep_val:
            assigned_rep = reps_by_email.get(rep_val.strip().lower())
            if assigned_rep is None:
                row_errors.append(f"Active sales rep '{rep_val}' not found.")

        if lead_status not in valid_statuses:
            row_errors.append(f"Invalid status '{lead_status}'.")

        if row_errors:
            error_rows.append(
                {
                    "row": row_num,
                    "full_name": full_name,
                    "phone_number": raw_phone,
                    "errors": row_errors,
                }
            )
            continue

        assert normalized_phone is not None and pipeline_obj is not None
        if normalized_phone in existing_phones:
            skipped_rows.append(
                {
                    "row": row_num,
                    "full_name": full_name,
                    "phone_number": normalized_phone,
                    "reason": "Duplicate phone number already exists in database.",
                }
            )
            continue
        if normalized_phone in seen_in_file:
            skipped_rows.append(
                {
                    "row": row_num,
                    "full_name": full_name,
                    "phone_number": normalized_phone,
                    "reason": "Duplicate phone number within CSV file.",
                }
            )
            continue

        seen_in_file.add(normalized_phone)
        valid_rows.append(
            {
                "row": row_num,
                "full_name": full_name,
                "phone_number": raw_phone,
                "normalized_phone_number": normalized_phone,
                "email": row.get("email", "").lower(),
                "location": row.get("location", ""),
                "father_name": row.get("father_name", ""),
                "mother_name": row.get("mother_name", ""),
                "pipeline_id": str(pipeline_obj.id),
                "pipeline_name": pipeline_obj.name,
                "assigned_to_id": str(assigned_rep.id) if assigned_rep else None,
                "assigned_to_email": assigned_rep.email if assigned_rep else None,
                "status": lead_status,
                "notes": row.get("notes", ""),
            }
        )

    return {
        "valid_rows": valid_rows,
        "skipped_rows": skipped_rows,
        "error_rows": error_rows,
        "summary": {
            "total_rows": len(valid_rows) + len(skipped_rows) + len(error_rows),
            "ready_to_import": len(valid_rows),
            "skipped_duplicates": len(skipped_rows),
            "failed_validation": len(error_rows),
        },
    }


class LeadImportPreviewView(APIView):
    """POST: Validate a CSV file without modifying PostgreSQL (Admin only)."""

    permission_classes = [IsAdmin]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary="Preview and validate CSV lead import (Admin only)",
        tags=["Leads"],
        request=CSVUploadSerializer,
    )
    def post(self, request):
        serializer = CSVUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        uploaded = serializer.validated_data["file"]
        if not uploaded.name.lower().endswith(".csv"):
            return Response(
                {"error": {"status_code": 400, "message": "Only .csv files are supported.", "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            result = _parse_and_validate_csv(uploaded)
        except ValueError as exc:
            return Response(
                {"error": {"status_code": 400, "message": str(exc), "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(result, status=status.HTTP_200_OK)


class LeadImportCommitView(APIView):
    """POST: Import valid non-duplicate rows from a CSV file atomically (Admin only)."""

    permission_classes = [IsAdmin]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        summary="Import leads from CSV file (Admin only)",
        tags=["Leads"],
        request=CSVUploadSerializer,
    )
    def post(self, request):
        serializer = CSVUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        uploaded = serializer.validated_data["file"]
        if not uploaded.name.lower().endswith(".csv"):
            return Response(
                {"error": {"status_code": 400, "message": "Only .csv files are supported.", "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            parsed = _parse_and_validate_csv(uploaded)
        except ValueError as exc:
            return Response(
                {"error": {"status_code": 400, "message": str(exc), "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        created_count = 0
        with transaction.atomic():
            for item in parsed["valid_rows"]:
                lead = Lead.objects.create(
                    full_name=item["full_name"],
                    phone_number=item["phone_number"],
                    email=item["email"],
                    location=item["location"],
                    father_name=item["father_name"],
                    mother_name=item["mother_name"],
                    pipeline_id=item["pipeline_id"],
                    assigned_to_id=item["assigned_to_id"],
                    status=item["status"],
                    notes=item["notes"],
                )
                LeadActivity.objects.create(
                    lead=lead,
                    activity_type=ActivityType.NOTE,
                    description=f"Imported via CSV into pipeline '{item['pipeline_name']}'.",
                    performed_by=request.user,
                )
                created_count += 1

        return Response(
            {
                "created": created_count,
                "skipped_duplicates": len(parsed["skipped_rows"]),
                "failed": len(parsed["error_rows"]),
                "skipped_rows": parsed["skipped_rows"],
                "error_rows": parsed["error_rows"],
            },
            status=status.HTTP_201_CREATED if created_count else status.HTTP_200_OK,
        )
