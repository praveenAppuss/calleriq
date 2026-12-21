# CallerIQ API Documentation

This directory holds OpenAPI references, internal service contracts, and WebSocket event schemas.

- **Django Core REST API:** Base path `/api/v1/` (health: `GET /api/v1/health/`)
- **FastAPI Call Gateway:** Base path `/api/v1/` (interactive OpenAPI: `/docs`, health: `GET /api/v1/health`)
- **Internal Service Contract (FastAPI → Django):** Authenticated via `X-Internal-Service-Token` header.
- **WebSocket Endpoint (planned Stage 02+):** `ws://<host>:8000/ws/calls/`

Detailed endpoint specifications will be added as domain modules are implemented.
