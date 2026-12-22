from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.calls.models import TelephonyIntegrationConfig


class Stage6TelephonyIntegrationTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="s6.admin@example.com",
            username="s6_admin",
            password="StrongPassword!1",
            role=UserRole.ADMIN,
        )
        self.manager = User.objects.create_user(
            email="s6.manager@example.com",
            username="s6_manager",
            password="StrongPassword!1",
            role=UserRole.MANAGER,
        )
        self.rep = User.objects.create_user(
            email="s6.rep@example.com",
            username="s6_rep",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
        )

    def test_integration_endpoints_are_admin_only(self) -> None:
        url = reverse("calls:integration-list")
        self.assertEqual(self.client.get(url).status_code, 401)

        self.client.force_authenticate(user=self.rep)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_authenticate(user=self.manager)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_admin_can_list_and_cannot_enable_unimplemented_vendor(self) -> None:
        self.client.force_authenticate(user=self.admin)
        resp = self.client.get(reverse("calls:integration-list"))
        self.assertEqual(resp.status_code, 200)
        items = {i["provider"]: i for i in resp.json()["integrations"]}
        self.assertEqual(items["MOCK"]["status_label"], "MOCK_ACTIVE")
        self.assertEqual(items["TWILIO"]["status_label"], "NOT_IMPLEMENTED")

        # Cannot enable placeholder provider
        blocked = self.client.patch(
            reverse("calls:integration-update", kwargs={"provider": "twilio"}),
            {"is_enabled": True},
            format="json",
        )
        self.assertEqual(blocked.status_code, 400)

        # Can toggle mock simulator cleanly
        disabled = self.client.patch(
            reverse("calls:integration-update", kwargs={"provider": "mock"}),
            {"is_enabled": False},
            format="json",
        )
        self.assertEqual(disabled.status_code, 200)
        self.assertFalse(TelephonyIntegrationConfig.objects.get(provider="MOCK").is_enabled)

    def test_invalid_provider_returns_404(self) -> None:
        self.client.force_authenticate(user=self.admin)
        resp = self.client.patch(
            reverse("calls:integration-update", kwargs={"provider": "unknown"}),
            {"is_enabled": False},
            format="json",
        )
        self.assertEqual(resp.status_code, 404)

    @override_settings()
    def test_env_secret_values_are_never_returned(self) -> None:
        import os

        old = os.environ.get("TWILIO_AUTH_TOKEN")
        os.environ["TWILIO_AUTH_TOKEN"] = "top-secret-token-xyz"
        try:
            self.client.force_authenticate(user=self.admin)
            resp = self.client.get(reverse("calls:integration-list"))
            self.assertEqual(resp.status_code, 200)
            self.assertNotIn("top-secret-token-xyz", resp.content.decode("utf-8"))
        finally:
            if old is None:
                os.environ.pop("TWILIO_AUTH_TOKEN", None)
            else:
                os.environ["TWILIO_AUTH_TOKEN"] = old
