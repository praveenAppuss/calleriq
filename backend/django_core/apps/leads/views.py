"""Thin DRF views for Lead list, detail, and activity history with strict RBAC."""

from django.db.models import Count
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics
from rest_framework.exceptions import PermissionDenied

from apps.accounts.models import UserRole
from apps.accounts.permissions import CanAccessLeadObject, IsSalesRepOrAbove
from apps.activities.models import LeadActivity
from apps.activities.serializers import LeadActivitySerializer

from .filters import LeadFilter
from .models import Lead
from .serializers import LeadDetailSerializer, LeadListSerializer


def _scope_leads_for_user(queryset, user):
    if user.role in {UserRole.ADMIN, UserRole.MANAGER}:
        return queryset
    return queryset.filter(assigned_to=user)


@extend_schema(summary="List leads (role-scoped)", tags=["Leads"])
class LeadListView(generics.ListAPIView):
    """Paginated leads list: ADMIN/MANAGER see all; SALES_REP sees only assigned leads."""

    serializer_class = LeadListSerializer
    permission_classes = [IsSalesRepOrAbove]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = LeadFilter
    search_fields = ["full_name", "phone_number", "normalized_phone_number", "email", "location"]
    ordering_fields = ["created_at", "updated_at", "full_name", "status"]
    ordering = ["-created_at"]

    def get_queryset(self):
        qs = Lead.objects.select_related("pipeline", "assigned_to")
        return _scope_leads_for_user(qs, self.request.user)


@extend_schema(summary="Retrieve lead details (role-scoped)", tags=["Leads"])
class LeadDetailView(generics.RetrieveAPIView):
    """Returns lead details only if the requester has access to the lead."""

    serializer_class = LeadDetailSerializer
    permission_classes = [IsSalesRepOrAbove, CanAccessLeadObject]
    lookup_field = "id"

    def get_queryset(self):
        return Lead.objects.select_related("pipeline", "assigned_to").annotate(
            activity_count=Count("activities", distinct=True),
            call_count=Count("call_logs", distinct=True),
        )


@extend_schema(summary="List lead activities (role-scoped)", tags=["Leads", "Activities"])
class LeadActivityListView(generics.ListAPIView):
    """Returns chronological activity timeline for an authorized lead."""

    serializer_class = LeadActivitySerializer
    permission_classes = [IsSalesRepOrAbove]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        lead = get_object_or_404(Lead, id=self.kwargs["id"])
        user = self.request.user
        if user.role == UserRole.SALES_REP and lead.assigned_to_id != user.id:
            raise PermissionDenied("You do not have permission to view this lead's activities.")
        qs = LeadActivity.objects.filter(lead=lead).select_related("performed_by")
        activity_type = self.request.query_params.get("activity_type")
        if activity_type:
            qs = qs.filter(activity_type=activity_type.upper())
        return qs
