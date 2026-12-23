"""Environment-driven settings for the CallerIQ Call Gateway service."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent


class Settings(BaseSettings):
    """Pydantic settings loaded from environment variables and root .env."""

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    gateway_env: str = Field(default="development", alias="GATEWAY_ENV")
    gateway_debug: bool = Field(default=True, alias="GATEWAY_DEBUG")
    gateway_host: str = Field(default="0.0.0.0", alias="GATEWAY_HOST")
    gateway_port: int = Field(default=8001, alias="GATEWAY_PORT")
    gateway_log_level: str = Field(default="INFO", alias="GATEWAY_LOG_LEVEL")
    gateway_allowed_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="GATEWAY_ALLOWED_ORIGINS",
    )

    django_internal_base_url: str = Field(
        default="http://127.0.0.1:8000",
        alias="DJANGO_INTERNAL_BASE_URL",
    )
    internal_service_token: str = Field(
        default="",
        alias="INTERNAL_SERVICE_TOKEN",
    )
    gateway_request_timeout_seconds: float = Field(
        default=5.0,
        alias="GATEWAY_REQUEST_TIMEOUT_SECONDS",
    )
    gateway_enable_mock_events: bool = Field(
        default=False,
        alias="GATEWAY_ENABLE_MOCK_EVENTS",
    )

    @property
    def allowed_origins_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.gateway_allowed_origins.split(",")
            if origin.strip()
        ]

    @property
    def is_production(self) -> bool:
        return self.gateway_env.strip().lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
