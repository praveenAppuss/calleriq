"""Role-scoped real-database summary endpoint for the CallerIQ Dashboard."""

from django.db.models import Count
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserRole
from apps.accounts.permissions import IsSalesRepOrAbove
from apps.activities.models import LeadActivity
from apps.calls.models import CallLog
from apps.leads.models import Lead, LeadStatus
from apps.pipelines.models import Pipeline


class RecentActivitySummarySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    lead_id = serializers.UUIDField()
    lead_name = serializers.CharField()
    activity_type = serializers.CharField()
    description = serializers.CharField()
    performed_by_name = serializers.CharField(allow_null=True)
    created_at = serializers.DateTimeField()


class StatusBreakdownItemSerializer(serializers.Serializer):
    status = serializers.CharField()
    count = serializers.IntegerField()


class DashboardSummarySerializer(serializers.Serializer):
    total_leads = serializers.IntegerField()
    new_leads = serializers.IntegerField()
    converted_leads = serializers.IntegerField()
    active_pipelines = serializers.IntegerField()
    total_calls = serializers.IntegerField()
    status_breakdown = StatusBreakdownItemSerializer(many=True)
    recent_activities = RecentActivitySummarySerializer(many=True)


class DashboardSummaryView(APIView):
    """Returns genuine, role-scoped CRM KPIs and recent activities."""

    permission_classes = [IsSalesRepOrAbove]

    @extend_schema(
        summary="Get role-scoped dashboard summary",
        tags=["Dashboard"],
        responses={200: DashboardSummarySerializer},
    )
    def get(self, request):
        user = request.user
        leads_qs = Lead.objects.filter(is_archived=False, is_demo=False)
        calls_qs = CallLog.objects.filter(is_demo=False)
        activities_qs = LeadActivity.objects.select_related("lead", "performed_by").filter(
            lead__is_demo=False
        )

        if user.role == UserRole.SALES_REP:
            leads_qs = leads_qs.filter(assigned_to=user)
            calls_qs = calls_qs.filter(representative=user)
            activities_qs = activities_qs.filter(lead__assigned_to=user)

        status_counts = {
            row["status"]: row["count"]
            for row in leads_qs.values("status").annotate(count=Count("id"))
        }
        status_breakdown = [
            {"status": st.value, "count": status_counts.get(st.value, 0)}
            for st in LeadStatus
        ]

        recent = [
            {
                "id": act.id,
                "lead_id": act.lead_id,
                "lead_name": act.lead.full_name,
                "activity_type": act.activity_type,
                "description": act.description,
                "performed_by_name": act.performed_by.full_name if act.performed_by else None,
                "created_at": act.created_at,
            }
            for act in activities_qs.order_by("-created_at")[:8]
        ]

        return Response(
            {
                "total_leads": leads_qs.count(),
                "new_leads": status_counts.get(LeadStatus.NEW, 0),
                "converted_leads": status_counts.get(LeadStatus.CONVERTED, 0),
                "active_pipelines": Pipeline.objects.filter(is_active=True, is_demo=False).count(),
                "total_calls": calls_qs.count(),
                "status_breakdown": status_breakdown,
                "recent_activities": recent,
            },
            status=status.HTTP_200_OK,
        )
