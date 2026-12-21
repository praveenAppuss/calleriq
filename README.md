# CallerIQ

**Real-Time Smart Caller ID & CRM Screen-Pop System**

CallerIQ is a modular, production-oriented SaaS CRM platform designed to identify incoming callers instantly, push real-time screen-pop context to sales representatives, and unify call activity with lead and pipeline management.

> **Current Stage:** Stage 04 — Complete Lead & Pipeline Management System.
> Lead CRUD (with safe soft archival), international E.164 phone lookup (`/api/v1/leads/lookup/`), Pipeline CRUD (safe deactivation), Lead assignment, automatic activity timeline, live role-scoped Dashboard, and React + Vitest suites are implemented. Live telephony ingestion & WebSocket screen-pops are scoped for Stage 05+.

## Problem Statement

Sales and support teams often answer incoming calls without knowing who is calling, which company they represent, or what happened in previous interactions. This creates slower response times, repetitive discovery questions, and fragmented call records.

## Core Objectives

- Identify incoming callers in real time and surface relevant CRM context immediately.
- Normalize webhook events across telephony providers behind a clean adapter layer.
- Keep CRM business logic and relational data under a single authoritative backend.
- Deliver a fast, refined, enterprise-grade web interface for sales teams.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 19, Vite, JavaScript, Redux Toolkit, React Router, Tailwind CSS, Lucide React, Axios |
| **Main Backend** | Python 3.13, Django 5.2, Django REST Framework, Django Channels, Daphne, SimpleJWT |
| **Call Event Service** | Python 3.13, FastAPI, Pydantic v2, Uvicorn, HTTPX |
| **Database** | PostgreSQL 16 (owned exclusively by Django) |
| **Real-Time** | Redis 7 + Django Channels + WebSockets |
| **Infrastructure & CI** | Docker, Docker Compose, GitHub Actions |

## Architecture Overview

- **Django Core (`backend/django_core`)**: Owns authentication, leads, pipelines, call history, activities, sales reps, PostgreSQL migrations, and WebSocket broadcasting.
- **FastAPI Call Gateway (`services/call_gateway`)**: Stateless telephony webhook adapter that validates and normalizes call events (`incoming_call`, `outgoing_call`, `call_answered`, `call_completed`, `call_failed`) and forwards them securely to Django using `X-Internal-Service-Token`.
- **Redis**: Serves as the Django Channels layer for real-time event fan-out.
- **React Web (`frontend/web`)**: Provides the CRM shell, navigation, dashboard preview, and future incoming call screen-pop experience.

See [System Architecture](docs/architecture/system-architecture.md) and [Architecture Decision Records](docs/architecture/decisions.md) for full details.

## Folder Structure

```text
CallerIQ/
├── frontend/web/              # React + Vite + Tailwind CSS + Redux Toolkit
├── backend/django_core/       # Django + DRF + Channels + SimpleJWT (sole DB owner)
├── services/call_gateway/     # FastAPI webhook adapter & event normalizer
├── infrastructure/
│   ├── docker/                # Service Dockerfiles
│   └── scripts/               # Local PowerShell helper scripts
├── docs/
│   ├── architecture/          # System architecture & ADRs
│   ├── api/                   # API & internal contract references
│   └── development/           # Setup & troubleshooting guides
├── .github/workflows/         # GitHub Actions CI pipeline
├── .editorconfig
├── .env.example
├── .gitignore
├── CONTRIBUTING.md
├── docker-compose.yml         # Local PostgreSQL & Redis
└── README.md
```

## Quick Start

1. **Configure environment**
   ```powershell
   Copy-Item .env.example .env
   ```
2. **Start PostgreSQL and Redis**
   ```powershell
   docker compose up -d postgres redis
   ```
3. **Run Django Core** (`http://localhost:8000/api/v1/health/`)
   ```powershell
   cd backend/django_core
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements/dev.txt
   python manage.py migrate
   python manage.py runserver 8000
   ```
4. **Run FastAPI Call Gateway** (`http://localhost:8001/docs`)
   ```powershell
   cd services/call_gateway
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements/dev.txt
   uvicorn app.main:app --reload --port 8001
   ```
5. **Run React Web App** (`http://localhost:5173`)
   ```powershell
   cd frontend/web
   npm install
   npm run dev
   ```

Detailed Windows setup steps, fallback flags (without Docker), and troubleshooting live in [docs/development/setup.md](docs/development/setup.md).

## Implementation Status

| Component | Stage 01 Status |
| --- | --- |
| Monorepo layout & Git standards | Complete |
| Django Core modular foundation & health endpoint | Complete |
| FastAPI Call Gateway, schemas, adapter interface & tests | Complete |
| React CRM shell & responsive navigation | Complete (static demo data on Dashboard) |
| Docker Compose (PostgreSQL + Redis) & CI workflow | Configured |
| Auth workflows, Lead CRUD, Telephony integrations, Live WS | Planned (Stage 02+) |
