"""Thin DRF views for CallLog history endpoints."""

from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics
from rest_framework.permissions import IsAuthenticated

from .filters import CallLogFilter
from .models import CallLog
from .serializers import CallLogSerializer


@extend_schema(summary="List call logs", tags=["Calls"])
class CallLogListView(generics.ListAPIView):
    """Paginated call history including known leads and unknown callers."""

    serializer_class = CallLogSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = CallLogFilter
    search_fields = ["phone_number", "normalized_phone_number", "provider_call_id", "lead__full_name"]
    ordering_fields = ["started_at", "duration_seconds", "status"]
    ordering = ["-started_at"]

    def get_queryset(self):
        return CallLog.objects.select_related("lead", "representative")
