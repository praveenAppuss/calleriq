"""CallerIQ Call Gateway FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import build_api_router
from app.core.config import get_settings
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.gateway_log_level)

    if settings.is_production and "*" in settings.allowed_origins_list:
        raise RuntimeError(
            "GATEWAY_ALLOWED_ORIGINS cannot contain '*' in production."
        )

    application = FastAPI(
        title="CallerIQ Call Gateway",
        description=(
            "Stateless telephony webhook adapter, event normalizer, and secure "
            "forwarder to CallerIQ Django Core."
        ),
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Internal-Service-Token"],
    )

    application.include_router(build_api_router(settings))
    return application


app = create_app()
