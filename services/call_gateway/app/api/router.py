"""API v1 router aggregator."""

from fastapi import APIRouter

from app.api.routes import dev_events, health, webhooks
from app.core.config import Settings


def build_api_router(settings: Settings) -> APIRouter:
    api_router = APIRouter(prefix="/api/v1")
    api_router.include_router(health.router)
    api_router.include_router(webhooks.router)

    # Strictly isolate development validation endpoint from production.
    if settings.gateway_enable_mock_events and not settings.is_production:
        api_router.include_router(dev_events.router)

    return api_router
