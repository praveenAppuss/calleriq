from fastapi.testclient import TestClient

from app.api.routes.mock_webhooks import get_django_client
from app.clients.django_client import DjangoEventClient
from app.main import app
from app.schemas.events import NormalizedCallEvent


class FakeDjangoClient(DjangoEventClient):
    def __init__(self) -> None:
        self.forwarded: list[NormalizedCallEvent] = []
        self.seen_events: set[str] = set()

    async def forward_event(self, event: NormalizedCallEvent) -> dict:
        duplicate = event.provider_event_id in self.seen_events
        self.seen_events.add(event.provider_event_id)
        self.forwarded.append(event)
        return {
            "duplicate": duplicate,
            "provider_event_id": event.provider_event_id,
            "call_status": "RINGING",
        }


def test_calls_health_endpoint() -> None:
    client = TestClient(app)
    resp = client.get("/api/v1/calls/health/")
    assert resp.status_code == 200
    assert resp.json()["subsystem"] == "calls"
    assert resp.json()["status"] == "ok"


def test_mock_incoming_outgoing_and_duplicate_forwarding() -> None:
    fake = FakeDjangoClient()
    app.dependency_overrides[get_django_client] = lambda: fake
    try:
        client = TestClient(app)

        incoming = client.post(
            "/api/v1/webhooks/mock/incoming/",
            json={
                "provider_event_id": "evt-inc-001",
                "call_id": "call-inc-001",
                "phone_number": "+91 98765 00101",
                "representative_email": "demo.rep1@example.com",
            },
        )
        assert incoming.status_code == 200
        assert incoming.json()["direction"] == "inbound"
        assert incoming.json()["django"]["duplicate"] is False
        assert fake.forwarded[-1].from_number == "+919876500101"

        # Replay exact same provider_event_id
        dup = client.post(
            "/api/v1/webhooks/mock/incoming/",
            json={
                "provider_event_id": "evt-inc-001",
                "call_id": "call-inc-001",
                "phone_number": "+91 98765 00101",
            },
        )
        assert dup.status_code == 200
        assert dup.json()["django"]["duplicate"] is True

        # Outgoing call
        outgoing = client.post(
            "/api/v1/webhooks/mock/outgoing/",
            json={
                "call_id": "call-out-001",
                "phone_number": "+1 (415) 555-0202",
                "representative_email": "demo.rep2@example.com",
            },
        )
        assert outgoing.status_code == 200
        assert outgoing.json()["direction"] == "outbound"
        assert fake.forwarded[-1].to_number == "+14155550202"

        # Lifecycle update
        completed = client.post(
            "/api/v1/webhooks/mock/events/",
            json={
                "call_id": "call-inc-001",
                "phone_number": "+919876500101",
                "direction": "inbound",
                "event_type": "call_completed",
                "duration_seconds": 125,
            },
        )
        assert completed.status_code == 200
        assert completed.json()["event_type"] == "call_completed"
    finally:
        app.dependency_overrides.clear()


def test_mock_webhook_rejects_invalid_phone_number() -> None:
    fake = FakeDjangoClient()
    app.dependency_overrides[get_django_client] = lambda: fake
    try:
        client = TestClient(app)
        resp = client.post(
            "/api/v1/webhooks/mock/incoming/",
            json={"call_id": "bad-call", "phone_number": "not-a-phone"},
        )
        assert resp.status_code == 422
    finally:
        app.dependency_overrides.clear()
