"""DRF views for CallLog history, internal event ingestion, and least-privilege screen-pop."""

from django.core.exceptions import ValidationError as DjangoValidationError
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import filters, generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserRole
from apps.accounts.permissions import IsSalesRepOrAbove
from apps.common.permissions import HasInternalServiceToken
from apps.leads.services import lookup_lead_by_phone

from .filters import CallLogFilter
from .models import CallLog
from .serializers import (
    CallLogSerializer,
    InternalCallEventSerializer,
    InternalEventResultSerializer,
    ScreenPopResponseSerializer,
)
from .services import build_screen_pop_payload, ingest_normalized_call_event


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
        qs = CallLog.objects.select_related("lead", "representative").filter(is_demo=False)
        user = self.request.user
        if user.role in {UserRole.ADMIN, UserRole.MANAGER}:
            return qs
        return qs.filter(representative=user)


class InternalCallEventIngestView(APIView):
    """Internal endpoint receiving normalized events from FastAPI call_gateway."""

    authentication_classes = []
    permission_classes = [HasInternalServiceToken]

    @extend_schema(
        summary="Ingest normalized call event (internal service only)",
        tags=["Calls"],
        request=InternalCallEventSerializer,
        responses={200: InternalEventResultSerializer},
    )
    def post(self, request):
        serializer = InternalCallEventSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = ingest_normalized_call_event(serializer.validated_data)
        except DjangoValidationError as exc:
            return Response(
                {"error": {"status_code": 400, "message": exc.messages[0], "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(result, status=status.HTTP_200_OK)


class ScreenPopLookupView(APIView):
    """Least-privilege caller identification endpoint for incoming screen-pops.

    Does NOT weaken `/api/v1/leads/lookup/`. If a caller belongs to another rep,
    only minimal masked caller identification is returned (no private lead fields,
    no email, no notes, no lead detail link).
    """

    permission_classes = [IsSalesRepOrAbove]

    @extend_schema(
        summary="Least-privilege caller screen-pop lookup",
        tags=["Calls"],
        parameters=[
            OpenApiParameter(
                name="phone",
                required=True,
                type=str,
                description="International phone number to identify",
            )
        ],
        responses={200: ScreenPopResponseSerializer},
    )
    def get(self, request):
        raw_phone = request.query_params.get("phone", "")
        try:
            normalized, lead = lookup_lead_by_phone(raw_phone)
        except DjangoValidationError as exc:
            return Response(
                {"error": {"status_code": 400, "message": exc.messages[0], "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payload = build_screen_pop_payload(
            normalized_phone=normalized,
            lead=lead,
            viewer=request.user,
        )
        return Response(payload, status=status.HTTP_200_OK)
