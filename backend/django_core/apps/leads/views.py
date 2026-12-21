"""Thin DRF views for Lead list, detail, and activity history endpoints."""

from django.db.models import Count
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics
from rest_framework.permissions import IsAuthenticated

from apps.activities.models import LeadActivity
from apps.activities.serializers import LeadActivitySerializer

from .filters import LeadFilter
from .models import Lead
from .serializers import LeadDetailSerializer, LeadListSerializer


@extend_schema(summary="List leads", tags=["Leads"])
class LeadListView(generics.ListAPIView):
    """Paginated list of leads with search, filtering, and query optimization."""

    serializer_class = LeadListSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = LeadFilter
    search_fields = ["full_name", "phone_number", "normalized_phone_number", "email", "location"]
    ordering_fields = ["created_at", "updated_at", "full_name", "status"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return Lead.objects.select_related("pipeline", "assigned_to")


@extend_schema(summary="Retrieve lead details", tags=["Leads"])
class LeadDetailView(generics.RetrieveAPIView):
    """Returns full lead record with related pipeline, representative, and counts."""

    serializer_class = LeadDetailSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "id"

    def get_queryset(self):
        return Lead.objects.select_related("pipeline", "assigned_to").annotate(
            activity_count=Count("activities", distinct=True),
            call_count=Count("call_logs", distinct=True),
        )


@extend_schema(summary="List lead activities", tags=["Leads", "Activities"])
class LeadActivityListView(generics.ListAPIView):
    """Returns chronological activity timeline for a specific lead."""

    serializer_class = LeadActivitySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        lead = get_object_or_404(Lead, id=self.kwargs["id"])
        qs = LeadActivity.objects.filter(lead=lead).select_related("performed_by")
        activity_type = self.request.query_params.get("activity_type")
        if activity_type:
            qs = qs.filter(activity_type=activity_type.upper())
        return qs
