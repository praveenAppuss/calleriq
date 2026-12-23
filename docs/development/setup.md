# CallerIQ — Local Development Setup Guide

This guide covers setting up CallerIQ on **Windows (PowerShell)**.

## Prerequisites

- **Git** 2.40+
- **Python** 3.13+ (with `pip` and `venv`)
- **Node.js** 20+ (with `npm`)
- **Docker Desktop** (recommended for local PostgreSQL 16 and Redis 7)

## 1. Environment File

From the `CallerIQ` repository root:

```powershell
Copy-Item .env.example .env
```

Replace placeholder secrets in `.env` before using in any shared environment.

## 2. Start PostgreSQL & Redis (Docker)

```powershell
.\infrastructure\scripts\start-infra.ps1
```

Or directly:

```powershell
docker compose up -d postgres redis
docker compose ps
```

> **If Docker is not installed:** You can still run Django locally and execute tests using the explicit opt-in SQLite + in-memory channel fallback documented in Step 3.

## 3. Django Core Backend (Daphne ASGI)

```powershell
cd backend/django_core
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements/dev.txt

# Standard mode (PostgreSQL + Redis running)
python manage.py migrate
python -m daphne -b 127.0.0.1 -p 8000 config.asgi:application

# Local fallback mode (without Docker)
$env:DJANGO_USE_SQLITE_FALLBACK="true"
$env:DJANGO_USE_INMEMORY_CHANNELS="true"
python manage.py migrate
python -m daphne -b 127.0.0.1 -p 8000 config.asgi:application
```

> **Important — Restart Daphne After Migrations or Code Changes:** Daphne does not auto-reload like `runserver`. Whenever you pull changes or run `python manage.py migrate`, stop and restart the Daphne process so it never runs stale model code against newly added NOT-NULL columns (which previously caused HTTP 500 `NotNullViolation` on `/api/v1/calls/internal/events/`).

Verify health: `GET http://localhost:8000/api/v1/health/`

Seed safe demo data (manual development use only — never runs automatically on startup):

```powershell
python manage.py seed_demo_data
```

**Safe Demo Record Cleanup Plan (once genuine accounts/data exist):**
1. Create a real non-demo `ADMIN` user, real pipelines, and import real leads via `/leads/import`.
2. Confirm real users can log in and see real leads/pipelines.
3. Explicitly remove only verified seeded rows inside a transaction (checking foreign-key references first): `provider='demo'` `CallLog` rows, `Demo Lead` `Lead` rows (and their activities), `[DEMO]` `Pipeline` rows, and `demo.*@example.com` `User` rows.

OpenAPI docs: `http://localhost:8000/api/docs/`

Run tests:

```powershell
python manage.py test apps
```

## 4. FastAPI Call Gateway

Open a new PowerShell window:

```powershell
cd services/call_gateway
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements/dev.txt
uvicorn app.main:app --reload --port 8001
```

Verify:
- Health: `GET http://localhost:8001/api/v1/health`
- Interactive OpenAPI docs: `http://localhost:8001/docs`

Run tests:

```powershell
pytest
```

## 5. React Web Frontend

Open a new PowerShell window:

```powershell
cd frontend/web
npm install
npm run dev
```

Open: `http://localhost:5173`

Production build verification:

```powershell
npm run build
```

## Troubleshooting

- **`docker` is not recognized:** Install Docker Desktop or use the Django local fallback flags above.
- **Port already in use:** Change `VITE_PORT`, uvicorn `--port`, or Django `runserver` port as needed.
- **PowerShell script execution policy:** Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` if activating `.venv\Scripts\Activate.ps1` is blocked.
- **CORS errors:** Confirm `DJANGO_CORS_ALLOWED_ORIGINS` and `GATEWAY_ALLOWED_ORIGINS` include your frontend origin (`http://localhost:5173`).
