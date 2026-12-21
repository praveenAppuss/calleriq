from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "calleriq-call-gateway"
    assert payload["status"] == "ok"
    assert "environment" in payload
    assert "timestamp" in payload


def test_webhook_placeholder_returns_501() -> None:
    response = client.post("/api/v1/webhooks/sample-provider", json={})
    assert response.status_code == 501
    assert "Stage 01" in response.json()["detail"]
