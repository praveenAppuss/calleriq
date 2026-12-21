"""Thin DRF views for CallLog history with strict RBAC scoping."""

from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics

from apps.accounts.models import UserRole
from apps.accounts.permissions import IsSalesRepOrAbove

from .filters import CallLogFilter
from .models import CallLog
from .serializers import CallLogSerializer


@extend_schema(summary="List call logs (role-scoped)", tags=["Calls"])
class CallLogListView(generics.ListAPIView):
    """ADMIN/MANAGER see all calls; SALES_REP sees only calls they handled."""

    serializer_class = CallLogSerializer
    permission_classes = [IsSalesRepOrAbove]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = CallLogFilter
    search_fields = ["phone_number", "normalized_phone_number", "provider_call_id", "lead__full_name"]
    ordering_fields = ["started_at", "duration_seconds", "status"]
    ordering = ["-started_at"]

    def get_queryset(self):
        qs = CallLog.objects.select_related("lead", "representative")
        user = self.request.user
        if user.role in {UserRole.ADMIN, UserRole.MANAGER}:
            return qs
        return qs.filter(representative=user)
