"""Health check and shared infrastructure endpoints."""

from datetime import datetime, timezone

from django.conf import settings
from django.db import connection
from django.db.utils import OperationalError
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthChecksDetailSerializer(serializers.Serializer):
    database = serializers.CharField()
    database_engine = serializers.CharField()


class HealthResponseSerializer(serializers.Serializer):
    service = serializers.CharField()
    status = serializers.CharField()
    timestamp = serializers.DateTimeField()
    checks = HealthChecksDetailSerializer()


class HealthCheckView(APIView):
    """Liveness and lightweight database connectivity check."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        summary="Service health check",
        tags=["Health"],
        responses={200: HealthResponseSerializer, 503: HealthResponseSerializer},
    )
    def get(self, request):
        db_status = "ok"
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except OperationalError:
            db_status = "unavailable"

        overall = "ok" if db_status == "ok" else "degraded"
        http_status = (
            status.HTTP_200_OK
            if overall == "ok"
            else status.HTTP_503_SERVICE_UNAVAILABLE
        )

        return Response(
            {
                "service": "calleriq-django-core",
                "status": overall,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "checks": {
                    "database": db_status,
                    "database_engine": settings.DATABASES["default"]["ENGINE"].split(".")[-1],
                },
            },
            status=http_status,
        )
