from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app


def test_providers_endpoint_requires_internal_token_in_production() -> None:
    prod_settings = Settings(
        GATEWAY_ENV="production",
        INTERNAL_SERVICE_TOKEN="prod-internal-secret",
        GATEWAY_ALLOWED_ORIGINS="https://app.example.com",
    )
    app.dependency_overrides[get_settings] = lambda: prod_settings
    try:
        client = TestClient(app)
        denied = client.get("/api/v1/providers/")
        assert denied.status_code == 403

        wrong = client.get(
            "/api/v1/providers/",
            headers={"X-Internal-Service-Token": "wrong"},
        )
        assert wrong.status_code == 403

        allowed = client.get(
            "/api/v1/providers/",
            headers={"X-Internal-Service-Token": "prod-internal-secret"},
        )
        assert allowed.status_code == 200
    finally:
        app.dependency_overrides.clear()
