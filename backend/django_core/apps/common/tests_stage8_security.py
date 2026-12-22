"""Stage 08 security regression tests: cross-rep WebSocket isolation & RBAC tampering."""

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User, UserRole
from apps.leads.models import Lead
from apps.pipelines.models import Pipeline
from config.asgi import application


class Stage8SecurityRegressionTests(TestCase):
    def setUp(self) -> None:
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="s8.admin@example.com",
            username="s8_admin",
            password="StrongPassword!1",
            role=UserRole.ADMIN,
        )
        self.rep1 = User.objects.create_user(
            email="s8.rep1@example.com",
            username="s8_rep1",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
        )
        self.rep2 = User.objects.create_user(
            email="s8.rep2@example.com",
            username="s8_rep2",
            password="StrongPassword!1",
            role=UserRole.SALES_REP,
        )
        self.pipeline = Pipeline.objects.create(name="Stage8 Security Pipeline")
        self.rep2_lead = Lead.objects.create(
            full_name="Private Rep2 Lead",
            phone_number="+14155550882",
            email="secret@example.com",
            notes="Confidential note",
            pipeline=self.pipeline,
            assigned_to=self.rep2,
        )

    def test_sales_rep_cannot_escalate_role_or_deactivate_accounts(self) -> None:
        self.client.force_authenticate(user=self.rep1)

        escalate = self.client.patch(
            reverse("users:user-detail-update", kwargs={"id": self.rep1.id}),
            {"role": UserRole.ADMIN},
            format="json",
        )
        self.assertEqual(escalate.status_code, 403)
        self.rep1.refresh_from_db()
        self.assertEqual(self.rep1.role, UserRole.SALES_REP)

        deactivate_admin = self.client.patch(
            reverse("users:user-status", kwargs={"id": self.admin.id}),
            {"is_active": False},
            format="json",
        )
        self.assertEqual(deactivate_admin.status_code, 403)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_sales_rep_cannot_modify_other_reps_lead(self) -> None:
        self.client.force_authenticate(user=self.rep1)
        patch = self.client.patch(
            reverse("leads:lead-detail", kwargs={"id": self.rep2_lead.id}),
            {"notes": "Tampered"},
            format="json",
        )
        self.assertEqual(patch.status_code, 403)
        self.rep2_lead.refresh_from_db()
        self.assertEqual(self.rep2_lead.notes, "Confidential note")

    def test_websocket_cross_representative_isolation_and_invalid_token(self) -> None:
        rep1_token = str(AccessToken.for_user(self.rep1))
        rep2_token = str(AccessToken.for_user(self.rep2))

        async def scenario():
            # Invalid JWT rejected with 4401
            bad_comm = WebsocketCommunicator(application, "/ws/calls/?token=invalid.jwt.token")
            connected, close_code = await bad_comm.connect()
            self.assertFalse(connected)
            self.assertEqual(close_code, 4401)

            c1 = WebsocketCommunicator(application, f"/ws/calls/?token={rep1_token}")
            c2 = WebsocketCommunicator(application, f"/ws/calls/?token={rep2_token}")
            self.assertTrue((await c1.connect())[0])
            self.assertTrue((await c2.connect())[0])
            await c1.receive_json_from()  # welcome
            await c2.receive_json_from()  # welcome

            layer = get_channel_layer()
            await layer.group_send(
                f"rep_{self.rep2.id}",
                {
                    "type": "call.event",
                    "event_type": "incoming_call",
                    "screen_pop": {"caller_name": "Private Rep2 Lead"},
                },
            )

            # rep2 receives its own event; rep1 receives NOTHING
            msg2 = await c2.receive_json_from(timeout=3)
            self.assertEqual(msg2["screen_pop"]["caller_name"], "Private Rep2 Lead")
            self.assertTrue(await c1.receive_nothing(timeout=0.5))

            await c1.disconnect()
            await c2.disconnect()

        async_to_sync(scenario)()
