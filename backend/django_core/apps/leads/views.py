"""Thin DRF views for Lead CRUD, phone lookup, assignment, and activities."""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import filters, generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserRole
from apps.accounts.permissions import (
    CanAccessLeadObject,
    IsAdminOrManager,
    IsSalesRepOrAbove,
)
from apps.activities.models import LeadActivity
from apps.activities.serializers import (
    LeadActivityCreateSerializer,
    LeadActivitySerializer,
)

from .filters import LeadFilter
from .models import Lead
from .serializers import (
    LeadAssignSerializer,
    LeadDetailSerializer,
    LeadListSerializer,
    LeadLookupMatchSerializer,
    LeadWriteSerializer,
)
from .services import (
    archive_lead,
    assign_lead,
    create_lead_with_activity,
    lookup_lead_by_phone,
    update_lead_with_activity,
)


def _scope_leads_for_user(queryset, user):
    if user.role in {UserRole.ADMIN, UserRole.MANAGER}:
        return queryset
    return queryset.filter(assigned_to=user)


class LeadListCreateView(generics.ListCreateAPIView):
    """GET: role-scoped paginated leads. POST: create lead with initial audit activity."""

    permission_classes = [IsSalesRepOrAbove]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = LeadFilter
    search_fields = ["full_name", "phone_number", "normalized_phone_number", "email", "location"]
    ordering_fields = ["created_at", "updated_at", "full_name", "status"]
    ordering = ["-created_at"]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return LeadWriteSerializer
        return LeadListSerializer

    def get_queryset(self):
        qs = Lead.objects.select_related("pipeline", "assigned_to").filter(
            is_archived=False,
            is_demo=False,
        )
        if self.request.query_params.get("include_archived") == "true" and self.request.user.role in {
            UserRole.ADMIN,
            UserRole.MANAGER,
        }:
            qs = Lead.objects.select_related("pipeline", "assigned_to").filter(is_demo=False)
        return _scope_leads_for_user(qs, self.request.user)

    @extend_schema(summary="List leads (role-scoped)", tags=["Leads"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        summary="Create lead",
        tags=["Leads"],
        request=LeadWriteSerializer,
        responses={201: LeadDetailSerializer},
    )
    def post(self, request, *args, **kwargs):
        serializer = LeadWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        lead = create_lead_with_activity(
            validated_data=serializer.validated_data,
            actor=request.user,
        )
        lead = (
            Lead.objects.select_related("pipeline", "assigned_to")
            .annotate(
                activity_count=Count("activities", distinct=True),
                call_count=Count("call_logs", distinct=True),
            )
            .get(pk=lead.pk)
        )
        return Response(LeadDetailSerializer(lead).data, status=status.HTTP_201_CREATED)


class LeadDetailUpdateArchiveView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE (soft archive) a single lead with strict object-level RBAC."""

    http_method_names = ["get", "patch", "delete", "head", "options"]
    permission_classes = [IsSalesRepOrAbove, CanAccessLeadObject]
    lookup_field = "id"

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return LeadWriteSerializer
        return LeadDetailSerializer

    def get_queryset(self):
        return Lead.objects.select_related("pipeline", "assigned_to").annotate(
            activity_count=Count("activities", distinct=True),
            call_count=Count("call_logs", distinct=True),
        )

    @extend_schema(summary="Retrieve lead details", tags=["Leads"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        summary="Update lead",
        tags=["Leads"],
        request=LeadWriteSerializer,
        responses={200: LeadDetailSerializer},
    )
    def patch(self, request, *args, **kwargs):
        lead = self.get_object()
        serializer = LeadWriteSerializer(
            lead, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        update_lead_with_activity(
            lead=lead,
            validated_data=serializer.validated_data,
            actor=request.user,
        )
        refreshed = self.get_queryset().get(pk=lead.pk)
        return Response(LeadDetailSerializer(refreshed).data, status=status.HTTP_200_OK)

    @extend_schema(summary="Archive lead (soft delete)", tags=["Leads"])
    def delete(self, request, *args, **kwargs):
        lead = self.get_object()
        if request.user.role == UserRole.SALES_REP:
            raise PermissionDenied("Only Admin or Manager can archive leads.")
        archive_lead(lead=lead, actor=request.user)
        return Response(
            {"detail": "Lead archived successfully.", "id": str(lead.id)},
            status=status.HTTP_200_OK,
        )


class LeadAssignView(APIView):
    """POST: Assign or unassign a lead (ADMIN / MANAGER only)."""

    permission_classes = [IsAdminOrManager]

    @extend_schema(
        summary="Assign lead to a sales representative",
        tags=["Leads"],
        request=LeadAssignSerializer,
        responses={200: LeadDetailSerializer},
    )
    def post(self, request, id):
        lead = get_object_or_404(Lead, id=id, is_archived=False)
        serializer = LeadAssignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assign_lead(
            lead=lead,
            representative=serializer.validated_data["assigned_to"],
            actor=request.user,
        )
        refreshed = (
            Lead.objects.select_related("pipeline", "assigned_to")
            .annotate(
                activity_count=Count("activities", distinct=True),
                call_count=Count("call_logs", distinct=True),
            )
            .get(pk=lead.pk)
        )
        return Response(LeadDetailSerializer(refreshed).data, status=status.HTTP_200_OK)


class LeadLookupView(APIView):
    """Fast, indexed caller ID lookup endpoint by phone number."""

    permission_classes = [IsSalesRepOrAbove]

    @extend_schema(
        summary="Lookup lead by phone number (Caller ID)",
        tags=["Leads"],
        parameters=[
            OpenApiParameter(
                name="phone",
                required=True,
                type=str,
                description="International phone number in any standard format",
            )
        ],
        responses={200: LeadLookupMatchSerializer, 404: LeadLookupMatchSerializer},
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

        if lead is None:
            return Response(
                {
                    "matched": False,
                    "is_new_caller": True,
                    "normalized_phone_number": normalized,
                    "lead": None,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        if request.user.role == UserRole.SALES_REP and lead.assigned_to_id != request.user.id:
            raise PermissionDenied("You do not have permission to access this lead.")

        return Response(
            {
                "matched": True,
                "is_new_caller": False,
                "normalized_phone_number": normalized,
                "lead": LeadListSerializer(lead).data,
            },
            status=status.HTTP_200_OK,
        )


class LeadActivityListCreateView(generics.ListCreateAPIView):
    """GET/POST chronological activity timeline entries for an authorized lead."""

    permission_classes = [IsSalesRepOrAbove]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return LeadActivityCreateSerializer
        return LeadActivitySerializer

    def _get_authorized_lead(self) -> Lead:
        lead = get_object_or_404(Lead, id=self.kwargs["id"])
        user = self.request.user
        if user.role == UserRole.SALES_REP and lead.assigned_to_id != user.id:
            raise PermissionDenied("You do not have permission to access this lead's activities.")
        return lead

    def get_queryset(self):
        lead = self._get_authorized_lead()
        qs = LeadActivity.objects.filter(lead=lead).select_related("performed_by")
        activity_type = self.request.query_params.get("activity_type")
        if activity_type:
            qs = qs.filter(activity_type=activity_type.upper())
        return qs

    @extend_schema(summary="List lead activities", tags=["Leads", "Activities"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        summary="Create lead activity",
        tags=["Leads", "Activities"],
        request=LeadActivityCreateSerializer,
        responses={201: LeadActivitySerializer},
    )
    def post(self, request, *args, **kwargs):
        lead = self._get_authorized_lead()
        serializer = LeadActivityCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        activity = LeadActivity.objects.create(
            lead=lead,
            performed_by=request.user,
            **serializer.validated_data,
        )
        return Response(
            LeadActivitySerializer(activity).data,
            status=status.HTTP_201_CREATED,
        )
