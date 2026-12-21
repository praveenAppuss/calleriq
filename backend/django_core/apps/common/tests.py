from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from apps.common.permissions import HasInternalServiceToken


class HealthCheckTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()

    def test_health_endpoint_returns_service_metadata(self) -> None:
        response = self.client.get(reverse("common:health-check"))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["service"], "calleriq-django-core")
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["checks"]["database"], "ok")
        self.assertIn("timestamp", payload)


class InternalServiceTokenPermissionTests(TestCase):
    def setUp(self) -> None:
        self.factory = RequestFactory()
        self.permission = HasInternalServiceToken()

    @override_settings(INTERNAL_SERVICE_TOKEN="test-secret-token")
    def test_allows_matching_token(self) -> None:
        request = self.factory.post(
            "/api/v1/calls/internal/events/",
            HTTP_X_INTERNAL_SERVICE_TOKEN="test-secret-token",
        )
        self.assertTrue(self.permission.has_permission(request, view=None))

    @override_settings(INTERNAL_SERVICE_TOKEN="test-secret-token")
    def test_rejects_missing_token(self) -> None:
        request = self.factory.post("/api/v1/calls/internal/events/")
        self.assertFalse(self.permission.has_permission(request, view=None))

    @override_settings(INTERNAL_SERVICE_TOKEN="test-secret-token")
    def test_rejects_invalid_token(self) -> None:
        request = self.factory.post(
            "/api/v1/calls/internal/events/",
            HTTP_X_INTERNAL_SERVICE_TOKEN="wrong-token",
        )
        self.assertFalse(self.permission.has_permission(request, view=None))
