import pytest
from fastapi.testclient import TestClient

from app.adapters.registry import UnknownProviderError, provider_registry
from app.main import app


def test_registry_lists_mock_and_placeholder_providers() -> None:
    statuses = {p["name"]: p for p in provider_registry.list_status()}
    assert statuses["mock"]["is_implemented"] is True
    for vendor in ("twilio", "exotel", "plivo", "vonage"):
        assert vendor in statuses
        assert statuses[vendor]["is_implemented"] is False
        assert statuses[vendor]["credentials_configured"] is False


def test_registry_rejects_unknown_provider() -> None:
    with pytest.raises(UnknownProviderError):
        provider_registry.get("nonexistent_vendor")


def test_placeholder_adapter_methods_raise_not_implemented() -> None:
    adapter = provider_registry.get("twilio")
    with pytest.raises(NotImplementedError):
        adapter.verify_signature({}, b"")
    with pytest.raises(NotImplementedError):
        adapter.normalize_event({})


def test_providers_endpoint_never_leaks_secret_values(monkeypatch) -> None:
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "super-secret-value-never-return")
    client = TestClient(app)
    resp = client.get("/api/v1/providers/")
    assert resp.status_code == 200
    raw = resp.text
    assert "super-secret-value-never-return" not in raw
    twilio = next(p for p in resp.json()["providers"] if p["name"] == "twilio")
    assert "TWILIO_AUTH_TOKEN" not in twilio["missing_env_vars"]
    assert "TWILIO_ACCOUNT_SID" in twilio["missing_env_vars"]
