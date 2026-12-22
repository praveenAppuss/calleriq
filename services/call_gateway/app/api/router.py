"""API v1 router aggregator."""

from fastapi import APIRouter

from app.api.routes import dev_events, health, mock_webhooks, providers, webhooks
from app.core.config import Settings


def build_api_router(settings: Settings) -> APIRouter:
    api_router = APIRouter(prefix="/api/v1")
    api_router.include_router(health.router)
    api_router.include_router(providers.router)
    api_router.include_router(webhooks.router)

    # Strictly isolate mock/development endpoints from production.
    if settings.gateway_enable_mock_events and not settings.is_production:
        api_router.include_router(dev_events.router)
        api_router.include_router(mock_webhooks.router)

    return api_router
