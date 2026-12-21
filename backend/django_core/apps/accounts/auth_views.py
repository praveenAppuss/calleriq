"""JWT authentication views: login, refresh, logout, me, and change-password."""

import logging

from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView


class DetailMessageSerializer(serializers.Serializer):
    detail = serializers.CharField()

from .auth_serializers import (
    AuthUserSerializer,
    ChangePasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
)

logger = logging.getLogger(__name__)


class LoginView(APIView):
    """Email + password JWT login with rate limiting."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "auth_login"

    @extend_schema(
        summary="Authenticate with email and password",
        tags=["Authentication"],
        request=LoginSerializer,
        responses={200: AuthUserSerializer},
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            logger.warning("auth_login_failed ip=%s", request.META.get("REMOTE_ADDR", "unknown"))
            return Response(serializer.errors, status=status.HTTP_401_UNAUTHORIZED)
        logger.info("auth_login_success user_id=%s", serializer.validated_data["user"]["id"])
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


@extend_schema(summary="Refresh JWT access token", tags=["Authentication"])
class ThrottledTokenRefreshView(TokenRefreshView):
    """Refresh JWT access token with rotation and rate limiting."""

    throttle_scope = "auth_refresh"


class LogoutView(APIView):
    """Blacklist the provided refresh token to end the session."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Logout and blacklist refresh token",
        tags=["Authentication"],
        request=LogoutSerializer,
        responses={200: DetailMessageSerializer},
    )
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        logger.info("auth_logout user_id=%s", request.user.id)
        return Response({"detail": "Successfully logged out."}, status=status.HTTP_200_OK)


class CurrentUserView(APIView):
    """Return the authenticated user's profile."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Get current authenticated user",
        tags=["Authentication"],
        responses={200: AuthUserSerializer},
    )
    def get(self, request):
        return Response(AuthUserSerializer(request.user).data, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    """Change password for the currently authenticated user."""

    permission_classes = [IsAuthenticated]
    throttle_scope = "auth_password"

    @extend_schema(
        summary="Change current user password",
        tags=["Authentication"],
        request=ChangePasswordSerializer,
        responses={200: DetailMessageSerializer},
    )
    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        logger.info("auth_password_changed user_id=%s", request.user.id)
        return Response(
            {"detail": "Password updated successfully."}, status=status.HTTP_200_OK
        )
