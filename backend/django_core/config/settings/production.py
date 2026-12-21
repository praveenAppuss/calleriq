"""Production settings for CallerIQ Django Core.

Enforces strict security invariants:
- No DEBUG mode
- No default secrets
- No wildcard CORS origins
- PostgreSQL and Redis required
"""

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403, F401
from .base import ALLOWED_HOSTS, CORS_ALLOWED_ORIGINS, INTERNAL_SERVICE_TOKEN, SECRET_KEY

DEBUG = False

if not SECRET_KEY or SECRET_KEY.startswith("django-insecure"):
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY must be set to a strong secret in production."
    )

if not INTERNAL_SERVICE_TOKEN:
    raise ImproperlyConfigured(
        "INTERNAL_SERVICE_TOKEN must be set in production."
    )

if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "DJANGO_ALLOWED_HOSTS must list explicit hostnames in production."
    )

if not CORS_ALLOWED_ORIGINS or "*" in CORS_ALLOWED_ORIGINS:
    raise ImproperlyConfigured(
        "DJANGO_CORS_ALLOWED_ORIGINS must not be empty or contain wildcards in production."
    )

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
