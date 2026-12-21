# CallerIQ — Monorepo Layout Reference

This repository separates independently deployable services while keeping a single source of truth for documentation, infrastructure, and CI configuration.

- `frontend/web`: React 18+ / Vite / Tailwind CSS / Redux Toolkit web application.
- `backend/django_core`: Django / DRF / Channels / SimpleJWT core CRM backend and sole owner of PostgreSQL.
- `services/call_gateway`: FastAPI webhook ingestion, validation, normalization, and forwarding service.
- `infrastructure/`: Container definitions and helper scripts.
- `docs/`: Architecture, ADRs, API contracts, and development guides.
- `.github/workflows/`: Automated CI pipelines.
