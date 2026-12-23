"""Atomic call control APIs (accept/reject/end/escalate) and DB-driven simulator leads."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserRole
from apps.accounts.permissions import IsSalesRepOrAbove
from apps.leads.models import Lead

from .models import CallLog
from .routing import (
    broadcast_call_claimed,
    broadcast_call_ended,
    claim_call_atomically,
    end_call_atomically,
    escalate_or_miss_call,
    reject_call_atomically,
)
from .services import broadcast_call_to_users, build_screen_pop_payload


class CallAcceptView(APIView):
    """POST: Atomically claim an incoming RINGING call (first acceptance wins)."""

    permission_classes = [IsSalesRepOrAbove]

    @extend_schema(summary="Atomically accept/claim an incoming call", tags=["Calls"])
    def post(self, request, id):
        ok, code, call_log = claim_call_atomically(call_id=id, rep=request.user)
        if not ok:
            if code == "NOT_FOUND":
                return Response({"detail": "Call not found."}, status=status.HTTP_404_NOT_FOUND)
            if code == "NOT_OFFERED":
                return Response(
                    {"detail": "You are not authorized to accept this call."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            return Response(
                {"detail": "Call has already been claimed or ended.", "code": code},
                status=status.HTTP_409_CONFLICT,
            )

        screen_pop = build_screen_pop_payload(
            normalized_phone=call_log.normalized_phone_number,
            lead=call_log.lead,
            call_log=call_log,
            viewer=request.user,
        )
        broadcast_call_claimed(call_log=call_log, claimed_by=request.user, screen_pop=screen_pop)
        return Response(
            {
                "status": "CLAIMED",
                "call_status": call_log.status,
                "handled_by_id": str(request.user.id),
                "screen_pop": screen_pop,
            },
            status=status.HTTP_200_OK,
        )


class CallRejectView(APIView):
    """POST: Reject an offered incoming RINGING call."""

    permission_classes = [IsSalesRepOrAbove]

    @extend_schema(summary="Reject an offered incoming call", tags=["Calls"])
    def post(self, request, id):
        ok, code, call_log = reject_call_atomically(call_id=id, rep=request.user)
        if not ok:
            if code == "NOT_FOUND":
                return Response({"detail": "Call not found."}, status=status.HTTP_404_NOT_FOUND)
            if code == "NOT_OFFERED":
                return Response({"detail": "Not authorized to reject this call."}, status=status.HTTP_403_FORBIDDEN)
            return Response({"detail": "Call cannot be rejected in its current state."}, status=status.HTTP_409_CONFLICT)

        broadcast_call_ended(call_log=call_log, final_status=call_log.status)
        return Response({"status": call_log.status, "call_log_id": str(call_log.id)}, status=status.HTTP_200_OK)


class CallEndView(APIView):
    """POST: End an active call, compute server duration, and dismiss popups."""

    permission_classes = [IsSalesRepOrAbove]

    @extend_schema(summary="End an active call", tags=["Calls"])
    def post(self, request, id):
        ok, code, call_log = end_call_atomically(call_id=id, actor=request.user)
        if not ok:
            if code == "NOT_FOUND":
                return Response({"detail": "Call not found."}, status=status.HTTP_404_NOT_FOUND)
            if code == "NOT_ALLOWED":
                return Response({"detail": "Not authorized to end this call."}, status=status.HTTP_403_FORBIDDEN)
            return Response({"detail": "Call has already ended."}, status=status.HTTP_409_CONFLICT)

        broadcast_call_ended(call_log=call_log, final_status=call_log.status)
        return Response(
            {
                "status": call_log.status,
                "call_log_id": str(call_log.id),
                "duration_seconds": call_log.duration_seconds,
            },
            status=status.HTTP_200_OK,
        )


class CallEscalateView(APIView):
    """POST: Escalate an unanswered PRIMARY call to fallback reps or mark MISSED."""

    permission_classes = [IsSalesRepOrAbove]

    @extend_schema(summary="Escalate unanswered call or mark MISSED", tags=["Calls"])
    def post(self, request, id):
        outcome, new_targets, call_log = escalate_or_miss_call(call_id=id)
        if outcome == "NOT_FOUND":
            return Response({"detail": "Call not found."}, status=status.HTTP_404_NOT_FOUND)
        if outcome == "FALLBACK" and call_log is not None:
            broadcast_call_to_users(
                normalized_phone=call_log.normalized_phone_number,
                lead=call_log.lead,
                call_log=call_log,
                event_type="incoming_call",
                target_users=new_targets,
            )
            return Response(
                {
                    "outcome": "FALLBACK",
                    "offered_to_ids": call_log.offered_to_ids,
                },
                status=status.HTTP_200_OK,
            )
        if outcome == "MISSED" and call_log is not None:
            broadcast_call_ended(call_log=call_log, final_status="MISSED")
            return Response({"outcome": "MISSED", "call_log_id": str(call_log.id)}, status=status.HTTP_200_OK)
        return Response({"outcome": outcome}, status=status.HTTP_200_OK)


class SimulatorLeadsView(APIView):
    """GET: Returns real PostgreSQL leads (optionally filtered by pipeline) for ADMIN/MANAGER simulator."""

    permission_classes = [IsSalesRepOrAbove]

    @extend_schema(summary="List database leads for call simulator", tags=["Calls"])
    def get(self, request):
        if request.user.role == UserRole.SALES_REP:
            return Response(
                {"detail": "Call simulator is restricted to Admin and Manager accounts."},
                status=status.HTTP_403_FORBIDDEN,
            )
        from apps.pipelines.models import Pipeline

        pipelines = [
            {
                "id": str(pipeline.id),
                "name": pipeline.name,
                "source_type": pipeline.source_type,
                "is_demo": pipeline.is_demo,
            }
            for pipeline in Pipeline.objects.filter(is_active=True).order_by("name")
        ]

        qs = Lead.objects.select_related("pipeline", "assigned_to").filter(is_archived=False)
        pipeline_id = request.query_params.get("pipeline")
        if pipeline_id:
            qs = qs.filter(pipeline_id=pipeline_id)
        leads = [
            {
                "id": str(lead.id),
                "full_name": lead.full_name,
                "phone_number": lead.normalized_phone_number,
                "location": lead.location,
                "pipeline_id": str(lead.pipeline_id) if lead.pipeline_id else None,
                "pipeline_name": lead.pipeline.name if lead.pipeline else None,
                "pipeline_source": lead.pipeline.source_type if lead.pipeline else None,
                "status": lead.status,
                "assigned_rep_name": lead.assigned_to.full_name if lead.assigned_to else "Unassigned",
                "is_demo": lead.is_demo,
            }
            for lead in qs.order_by("full_name")[:200]
        ]
        return Response({"leads": leads, "pipelines": pipelines}, status=status.HTTP_200_OK)


class CallCreateLeadView(APIView):
    """POST: Create a Lead from an unknown-caller CallLog and link the call atomically."""

    permission_classes = [IsSalesRepOrAbove]

    @extend_schema(summary="Create lead from unknown caller and link call", tags=["Calls"])
    def post(self, request, id):
        from django.db import transaction
        from rest_framework import serializers

        from apps.activities.models import ActivityType, LeadActivity
        from apps.leads.models import LeadStatus
        from apps.pipelines.models import Pipeline

        class _PayloadSerializer(serializers.Serializer):
            full_name = serializers.CharField(max_length=160)
            pipeline = serializers.UUIDField()
            location = serializers.CharField(max_length=160, required=False, allow_blank=True, default="")
            father_name = serializers.CharField(max_length=160, required=False, allow_blank=True, default="")
            mother_name = serializers.CharField(max_length=160, required=False, allow_blank=True, default="")
            notes = serializers.CharField(required=False, allow_blank=True, default="")

        serializer = _PayloadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            call_log = (
                CallLog.objects.select_for_update(of=("self",))
                .select_related("lead", "representative", "handled_by")
                .filter(id=id)
                .first()
            )
            if call_log is None:
                return Response({"detail": "Call not found."}, status=status.HTTP_404_NOT_FOUND)

            user = request.user
            if user.role == UserRole.SALES_REP:
                offered = {str(x) for x in (call_log.offered_to_ids or [])}
                is_owner = (
                    call_log.handled_by_id == user.id
                    or call_log.representative_id == user.id
                    or str(user.id) in offered
                )
                if not is_owner:
                    return Response(
                        {"detail": "You are not authorized to create a lead for this call."},
                        status=status.HTTP_403_FORBIDDEN,
                    )

            if call_log.lead_id is not None:
                return Response(
                    {"detail": "This call is already linked to an existing lead."},
                    status=status.HTTP_409_CONFLICT,
                )

            if Lead.objects.filter(normalized_phone_number=call_log.normalized_phone_number).exists():
                return Response(
                    {"detail": "A lead with this phone number already exists."},
                    status=status.HTTP_409_CONFLICT,
                )

            pipeline = Pipeline.objects.filter(id=data["pipeline"], is_active=True).first()
            if pipeline is None:
                return Response(
                    {"pipeline": ["Selected pipeline does not exist or is inactive."]},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            assigned_to = (
                user
                if user.role == UserRole.SALES_REP
                else (call_log.handled_by or call_log.representative)
            )
            lead = Lead.objects.create(
                full_name=data["full_name"].strip(),
                phone_number=call_log.normalized_phone_number,
                location=data["location"].strip(),
                father_name=data["father_name"].strip(),
                mother_name=data["mother_name"].strip(),
                pipeline=pipeline,
                assigned_to=assigned_to,
                status=LeadStatus.NEW,
                notes=data["notes"].strip(),
                is_demo=bool(call_log.is_demo),
            )
            call_log.lead = lead
            call_log.save(update_fields=["lead", "updated_at"])

            LeadActivity.objects.create(
                lead=lead,
                activity_type=ActivityType.NOTE,
                description=f"Lead created from incoming call ({call_log.normalized_phone_number}).",
                performed_by=user,
            )

        screen_pop = build_screen_pop_payload(
            normalized_phone=call_log.normalized_phone_number,
            lead=lead,
            call_log=call_log,
            viewer=user,
        )
        return Response(
            {
                "lead_id": str(lead.id),
                "call_log_id": str(call_log.id),
                "full_name": lead.full_name,
                "phone_number": lead.normalized_phone_number,
                "pipeline_name": pipeline.name,
                "is_demo": lead.is_demo,
                "screen_pop": screen_pop,
            },
            status=status.HTTP_201_CREATED,
        )
