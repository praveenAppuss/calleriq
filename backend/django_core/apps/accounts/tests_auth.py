from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.activities.models import ActivityType, LeadActivity
from apps.calls.models import CallDirection, CallLog, CallStatus
from apps.leads.models import Lead
from apps.pipelines.models import Pipeline


class AuthAndRBACTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="admin.test@example.com",
            username="admin_t",
            password="StrongAdminPassword!1",
            role=UserRole.ADMIN,
        )
        self.manager = User.objects.create_user(
            email="manager.test@example.com",
            username="manager_t",
            password="StrongManagerPassword!1",
            role=UserRole.MANAGER,
        )
        self.rep1 = User.objects.create_user(
            email="rep1.test@example.com",
            username="rep1_t",
            password="StrongRepPassword!1",
            role=UserRole.SALES_REP,
        )
        self.rep2 = User.objects.create_user(
            email="rep2.test@example.com",
            username="rep2_t",
            password="StrongRepPassword!2",
            role=UserRole.SALES_REP,
        )
        self.pipeline = Pipeline.objects.create(name="RBAC Pipeline")
        self.lead_rep1 = Lead.objects.create(
            full_name="Rep One Lead",
            phone_number="+14155550701",
            pipeline=self.pipeline,
            assigned_to=self.rep1,
        )
        self.lead_rep2 = Lead.objects.create(
            full_name="Rep Two Lead",
            phone_number="+14155550702",
            pipeline=self.pipeline,
            assigned_to=self.rep2,
        )
        LeadActivity.objects.create(
            lead=self.lead_rep2,
            activity_type=ActivityType.NOTE,
            description="Private rep2 lead note.",
            performed_by=self.rep2,
        )
        self.call_rep1 = CallLog.objects.create(
            lead=self.lead_rep1,
            phone_number=self.lead_rep1.phone_number,
            representative=self.rep1,
            direction=CallDirection.INBOUND,
            status=CallStatus.COMPLETED,
            provider="demo",
            provider_call_id="rbac-call-1",
            started_at=timezone.now(),
            duration_seconds=45,
        )
        self.call_rep2 = CallLog.objects.create(
            lead=self.lead_rep2,
            phone_number=self.lead_rep2.phone_number,
            representative=self.rep2,
            direction=CallDirection.OUTBOUND,
            status=CallStatus.COMPLETED,
            provider="demo",
            provider_call_id="rbac-call-2",
            started_at=timezone.now(),
            duration_seconds=120,
        )

    def _login(self, email: str, password: str):
        return self.client.post(
            reverse("accounts:login"),
            {"email": email, "password": password},
            format="json",
        )

    def test_login_success_and_me_endpoint(self) -> None:
        resp = self._login("rep1.test@example.com", "StrongRepPassword!1")
        self.assertEqual(resp.status_code, 200)
        tokens = resp.json()
        self.assertIn("access", tokens)
        self.assertIn("refresh", tokens)
        self.assertEqual(tokens["user"]["email"], "rep1.test@example.com")
        self.assertNotIn("password", tokens["user"])

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        me = self.client.get(reverse("accounts:me"))
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["role"], UserRole.SALES_REP)

    def test_login_rejects_invalid_password_and_unknown_email(self) -> None:
        bad_pw = self._login("rep1.test@example.com", "WrongPassword!")
        self.assertEqual(bad_pw.status_code, 401)
        bad_email = self._login("nobody@example.com", "StrongRepPassword!1")
        self.assertEqual(bad_email.status_code, 401)

    def test_refresh_token_rotation_and_logout_blacklist(self) -> None:
        login_data = self._login("rep1.test@example.com", "StrongRepPassword!1").json()
        refresh_1 = login_data["refresh"]

        refreshed = self.client.post(
            reverse("accounts:token-refresh"),
            {"refresh": refresh_1},
            format="json",
        )
        self.assertEqual(refreshed.status_code, 200)
        new_access = refreshed.json()["access"]
        refresh_2 = refreshed.json()["refresh"]

        # Old rotated refresh token must now fail
        reuse = self.client.post(
            reverse("accounts:token-refresh"),
            {"refresh": refresh_1},
            format="json",
        )
        self.assertEqual(reuse.status_code, 401)

        # Logout blacklists refresh_2
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {new_access}")
        logout = self.client.post(
            reverse("accounts:logout"),
            {"refresh": refresh_2},
            format="json",
        )
        self.assertEqual(logout.status_code, 200)

        after_logout = self.client.post(
            reverse("accounts:token-refresh"),
            {"refresh": refresh_2},
            format="json",
        )
        self.assertEqual(after_logout.status_code, 401)

    def test_invalid_bearer_token_rejected(self) -> None:
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-valid-jwt")
        resp = self.client.get(reverse("accounts:me"))
        self.assertEqual(resp.status_code, 401)

    def test_change_password_workflow(self) -> None:
        self.client.force_authenticate(user=self.rep1)
        bad = self.client.post(
            reverse("accounts:change-password"),
            {
                "current_password": "Wrong",
                "new_password": "NewStrongPassword!99",
                "confirm_new_password": "NewStrongPassword!99",
            },
            format="json",
        )
        self.assertEqual(bad.status_code, 400)

        ok = self.client.post(
            reverse("accounts:change-password"),
            {
                "current_password": "StrongRepPassword!1",
                "new_password": "NewStrongPassword!99",
                "confirm_new_password": "NewStrongPassword!99",
            },
            format="json",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(
            self._login("rep1.test@example.com", "NewStrongPassword!99").status_code,
            200,
        )

    def test_sales_rep_cannot_access_other_rep_data(self) -> None:
        self.client.force_authenticate(user=self.rep1)

        leads_list = self.client.get(reverse("leads:lead-list"))
        self.assertEqual(leads_list.status_code, 200)
        self.assertEqual(leads_list.json()["count"], 1)
        self.assertEqual(leads_list.json()["results"][0]["id"], str(self.lead_rep1.id))

        forbidden_detail = self.client.get(
            reverse("leads:lead-detail", kwargs={"id": self.lead_rep2.id})
        )
        self.assertEqual(forbidden_detail.status_code, 403)

        forbidden_acts = self.client.get(
            reverse("leads:lead-activities", kwargs={"id": self.lead_rep2.id})
        )
        self.assertEqual(forbidden_acts.status_code, 403)

        calls_list = self.client.get(reverse("calls:call-list"))
        self.assertEqual(calls_list.status_code, 200)
        self.assertEqual(calls_list.json()["count"], 1)
        self.assertEqual(calls_list.json()["results"][0]["id"], str(self.call_rep1.id))

    def test_manager_can_monitor_team_but_cannot_manage_users(self) -> None:
        self.client.force_authenticate(user=self.manager)
        self.assertEqual(self.client.get(reverse("leads:lead-list")).json()["count"], 2)
        self.assertEqual(self.client.get(reverse("calls:call-list")).json()["count"], 2)

        users = self.client.get(reverse("users:user-list-create"))
        self.assertEqual(users.status_code, 200)
        roles = {u["role"] for u in users.json()["results"]}
        self.assertEqual(roles, {UserRole.SALES_REP})

        create_denied = self.client.post(
            reverse("users:user-list-create"),
            {
                "email": "blocked@example.com",
                "username": "blocked_u",
                "password": "StrongPassword!123",
                "role": UserRole.SALES_REP,
            },
            format="json",
        )
        self.assertEqual(create_denied.status_code, 403)

    def test_admin_user_management_and_self_protection(self) -> None:
        self.client.force_authenticate(user=self.admin)

        created = self.client.post(
            reverse("users:user-list-create"),
            {
                "email": "newrep@example.com",
                "username": "newrep_u",
                "first_name": "New",
                "last_name": "Rep",
                "phone_number": "+14155550799",
                "role": UserRole.SALES_REP,
                "password": "StrongNewPassword!1",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        new_user_id = created.json()["id"]
        self.assertNotIn("password", created.json())

        # Admin cannot change own role or deactivate self
        self_role = self.client.patch(
            reverse("users:user-detail-update", kwargs={"id": self.admin.id}),
            {"role": UserRole.SALES_REP},
            format="json",
        )
        self.assertEqual(self_role.status_code, 400)

        self_deactivate = self.client.patch(
            reverse("users:user-status", kwargs={"id": self.admin.id}),
            {"is_active": False},
            format="json",
        )
        self.assertEqual(self_deactivate.status_code, 400)

        # Admin can deactivate another user
        deactivate = self.client.patch(
            reverse("users:user-status", kwargs={"id": new_user_id}),
            {"is_active": False},
            format="json",
        )
        self.assertEqual(deactivate.status_code, 200)
        self.assertFalse(deactivate.json()["is_active"])

    def test_representatives_endpoint_includes_lead_counts(self) -> None:
        self.client.force_authenticate(user=self.rep1)
        self.assertEqual(
            self.client.get(reverse("representatives:representative-list")).status_code,
            403,
        )

        self.client.force_authenticate(user=self.manager)
        reps = self.client.get(reverse("representatives:representative-list"))
        self.assertEqual(reps.status_code, 200)
        self.assertEqual(reps.json()["count"], 2)
        for rep in reps.json()["results"]:
            self.assertEqual(rep["assigned_lead_count"], 1)
