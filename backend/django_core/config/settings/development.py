"""Development settings for CallerIQ Django Core."""

import os

from .base import *  # noqa: F403, F401
from .base import BASE_DIR, env_bool

DEBUG = env_bool("DJANGO_DEBUG", default=True)

# Use an explicit development-only fallback key only when unset locally.
if not SECRET_KEY:  # noqa: F405
    SECRET_KEY = "django-insecure-calleriq-dev-only-change-in-env"

if not INTERNAL_SERVICE_TOKEN:  # noqa: F405
    INTERNAL_SERVICE_TOKEN = "dev-only-internal-token-change-in-env"

# Allow explicit opt-in SQLite fallback for local development when Docker/PostgreSQL is unavailable.
if env_bool("DJANGO_USE_SQLITE_FALLBACK", default=False):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# Allow explicit opt-in in-memory channel layer & cache when Redis is unavailable locally.
if env_bool("DJANGO_USE_INMEMORY_CHANNELS", default=False):
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels.layers.InMemoryChannelLayer",
        }
    }
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }

REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ),
}

EMAIL_BACKEND = os.getenv(
    "DJANGO_EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)
