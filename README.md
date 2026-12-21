# CallerIQ

**Real-Time Smart Caller ID & CRM Screen-Pop System**

CallerIQ is a modular, production-oriented CRM platform designed to identify incoming callers in real time, surface full customer context via instant screen-pops, and streamline sales representative workflows.

> **Status:** Stage 01 — Project Foundation & Architecture (complete scaffolding; business modules scheduled for subsequent stages).

## Quick Links

- [System Architecture](docs/architecture/system-architecture.md)
- [Architecture Decision Records (ADRs)](docs/architecture/decisions.md)
- [Development Setup Guide](docs/development/setup.md)
- [Contributing Guidelines](CONTRIBUTING.md)

## Repository Overview

```text
CallerIQ/
├── frontend/web/              # React + Vite + Tailwind CSS + Redux Toolkit
├── backend/django_core/       # Django + DRF + Channels + SimpleJWT (sole DB owner)
├── services/call_gateway/     # FastAPI telephony webhook adapter & normalizer
├── infrastructure/            # Dockerfiles & local helper scripts
├── docs/                      # Architecture, API, and development docs
├── .github/workflows/         # GitHub Actions CI workflows
├── docker-compose.yml         # Local PostgreSQL & Redis infrastructure
├── .env.example               # Environment configuration template
└── CONTRIBUTING.md            # Repository workflow & standards
```

Full setup, architecture, and verification details are documented under [`docs/`](docs/).
