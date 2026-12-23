"""Server-side sales representative availability toggle endpoint."""

from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .auth_serializers import AuthUserSerializer


class AvailabilitySerializer(serializers.Serializer):
    is_available = serializers.BooleanField()


class AvailabilityUpdateView(APIView):
    """PATCH: Authenticated user updates their own availability for smart call routing."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Update own call routing availability",
        tags=["Authentication"],
        request=AvailabilitySerializer,
        responses={200: AuthUserSerializer},
    )
    def patch(self, request):
        serializer = AvailabilitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.is_available = serializer.validated_data["is_available"]
        request.user.save(update_fields=["is_available", "updated_at"])
        return Response(AuthUserSerializer(request.user).data, status=status.HTTP_200_OK)
