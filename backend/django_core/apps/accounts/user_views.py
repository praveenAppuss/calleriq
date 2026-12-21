"""User and Sales Representative management API views."""

import logging

from django.db.models import Count
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User, UserRole
from .permissions import IsAdmin, IsAdminOrManager
from .user_serializers import (
    RepresentativeSerializer,
    UserCreateSerializer,
    UserDetailSerializer,
    UserStatusSerializer,
    UserUpdateSerializer,
)

logger = logging.getLogger(__name__)


class UserListCreateView(generics.ListCreateAPIView):
    """GET: ADMIN/MANAGER list users. POST: ADMIN creates a new user."""

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["email", "username", "first_name", "last_name", "phone_number"]
    ordering_fields = ["created_at", "email", "role", "is_active"]
    ordering = ["-created_at"]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdmin()]
        return [IsAdminOrManager()]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return UserCreateSerializer
        return UserDetailSerializer

    def get_queryset(self):
        qs = User.objects.all()
        user = self.request.user
        # Managers can only view SALES_REP accounts, not ADMIN accounts.
        if user.role == UserRole.MANAGER:
            qs = qs.filter(role=UserRole.SALES_REP)
        role = self.request.query_params.get("role")
        is_active = self.request.query_params.get("is_active")
        if role:
            qs = qs.filter(role=role.upper())
        if is_active in {"true", "false"}:
            qs = qs.filter(is_active=(is_active == "true"))
        return qs

    @extend_schema(summary="List users", tags=["Users"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(summary="Create user (Admin only)", tags=["Users"])
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        logger.info("user_created user_id=%s by=%s role=%s", user.id, request.user.id, user.role)
        return Response(UserDetailSerializer(user).data, status=status.HTTP_201_CREATED)


class UserDetailUpdateView(generics.RetrieveUpdateAPIView):
    """GET: ADMIN/MANAGER view user. PATCH: ADMIN updates user (no self role escalation)."""

    http_method_names = ["get", "patch", "head", "options"]
    lookup_field = "id"

    def get_permissions(self):
        if self.request.method == "PATCH":
            return [IsAdmin()]
        return [IsAdminOrManager()]

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return UserUpdateSerializer
        return UserDetailSerializer

    def get_queryset(self):
        qs = User.objects.all()
        if self.request.user.role == UserRole.MANAGER:
            qs = qs.filter(role=UserRole.SALES_REP)
        return qs

    @extend_schema(summary="Retrieve user details", tags=["Users"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(summary="Update user (Admin only)", tags=["Users"])
    def patch(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(
            instance, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        logger.info("user_updated user_id=%s by=%s", user.id, request.user.id)
        return Response(UserDetailSerializer(user).data, status=status.HTTP_200_OK)


class UserStatusUpdateView(APIView):
    """PATCH: Activate or deactivate a user account (Admin only)."""

    permission_classes = [IsAdmin]

    @extend_schema(
        summary="Activate or deactivate user (Admin only)",
        tags=["Users"],
        request=UserStatusSerializer,
        responses={200: UserDetailSerializer},
    )
    def patch(self, request, id):
        user = get_object_or_404(User, id=id)
        serializer = UserStatusSerializer(
            data=request.data,
            context={"request": request, "instance": user},
        )
        serializer.is_valid(raise_exception=True)
        user.is_active = serializer.validated_data["is_active"]
        user.save(update_fields=["is_active", "updated_at"])
        logger.info(
            "user_status_changed user_id=%s is_active=%s by=%s",
            user.id,
            user.is_active,
            request.user.id,
        )
        return Response(UserDetailSerializer(user).data, status=status.HTTP_200_OK)


@extend_schema(summary="List sales representatives", tags=["Representatives"])
class RepresentativeListView(generics.ListAPIView):
    """ADMIN/MANAGER listing of sales representatives with assigned lead counts."""

    serializer_class = RepresentativeSerializer
    permission_classes = [IsAdminOrManager]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["first_name", "last_name", "email", "phone_number"]
    ordering_fields = ["first_name", "last_name", "assigned_lead_count", "is_active"]
    ordering = ["first_name", "last_name"]

    def get_queryset(self):
        qs = (
            User.objects.filter(role=UserRole.SALES_REP)
            .annotate(assigned_lead_count=Count("assigned_leads", distinct=True))
        )
        is_active = self.request.query_params.get("is_active")
        if is_active in {"true", "false"}:
            qs = qs.filter(is_active=(is_active == "true"))
        return qs
