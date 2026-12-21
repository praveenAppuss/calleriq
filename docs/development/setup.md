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

## 3. Django Core Backend

```powershell
cd backend/django_core
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements/dev.txt

# Standard mode (PostgreSQL + Redis running)
python manage.py migrate
python manage.py runserver 8000

# Local fallback mode (without Docker)
$env:DJANGO_USE_SQLITE_FALLBACK="true"
$env:DJANGO_USE_INMEMORY_CHANNELS="true"
python manage.py migrate
python manage.py runserver 8000
```

Verify health: `GET http://localhost:8000/api/v1/health/`

Seed safe demo data (development only, repeatable):

```powershell
python manage.py seed_demo_data
```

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
