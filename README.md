# CallerIQ

**Real-Time Smart Caller ID & CRM Screen-Pop System**

CallerIQ identifies incoming callers directly from PostgreSQL and delivers real-time screen-pop notifications to sales representatives over authenticated WebSockets.

> **Current Status:** Complete simulated-call end-to-end workflow (Mock Telephony Adapter → FastAPI Call Gateway → Django Core → PostgreSQL 16 → Redis 7 / Django Channels → React Sales Call Console & Caller Screen-Pop). Real-world telephony provider webhooks and mobile SIM call detection are **not** activated in this build.

## Key Features

- **Real-Time Caller Identification:** E.164 international phone normalization with unique indexed PostgreSQL lookup (`uq_lead_normalized_phone`, `idx_lead_active_phone`).
- **Existing Customer Screen-Pop:** Displays customer name, phone number, location, pipeline/source, enquiry details (`notes`), total inbound & outbound calls, previous **inbound** and **outbound** call handlers, and the latest `LeadActivity` pipeline history.
- **Unknown Caller Workflow:** Displays a clear `NEW` badge and phone number with zero invented details, plus an optional **Create Lead** modal that atomically links the active `CallLog` without creating duplicates.
- **Smart Call Routing & Console (`/console`):** Routes incoming calls to the assigned available rep first, then escalates to eligible fallback reps; atomic first-acceptance-wins claiming, Accept/Reject/End Call controls, availability toggle, and role-scoped call history.
- **Database-Driven Call Simulator (`/simulator`):** Restricted to `ADMIN` and `MANAGER`. Selects existing dummy or genuine leads (with pipeline filtering) or accepts manual unknown phone numbers. Caller identification always matches strictly by phone number in PostgreSQL.
- **Demo vs. Genuine Data Separation:** Explicit `is_demo` boolean markers on `Pipeline`, `Lead`, and `CallLog` keep dummy enquiries and `mock`/`demo` call logs out of normal operational dashboards, lists, and KPIs while remaining usable inside `/simulator`.
- **Security & RBAC:** JWT authentication with refresh rotation & logout blacklisting, strict `ADMIN` / `MANAGER` / `SALES_REP` enforcement, least-privilege screen-pop masking for cross-rep callers, and `X-Internal-Service-Token` authentication between FastAPI and Django.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 19, Vite, JavaScript, Redux Toolkit, React Router, Tailwind CSS, Lucide React, Axios |
| **Main Backend** | Python 3.13, Django 5.2, Django REST Framework, Django Channels, Daphne (ASGI), SimpleJWT |
| **Call Event Service** | Python 3.13, FastAPI, Pydantic v2, Uvicorn, HTTPX (pooled keep-alive client) |
| **Database** | PostgreSQL 16 (sole source of truth, owned exclusively by Django) |
| **Real-Time & Cache** | Redis 7 + Django Channels + WebSockets |
| **Infrastructure** | Docker, Docker Compose, GitHub Actions |

## Folder Structure

```text
CallerIQ/
├── frontend/web/              # React + Vite + Tailwind CSS + Redux Toolkit
├── backend/django_core/       # Django + DRF + Channels + Daphne (sole DB owner)
├── services/call_gateway/     # FastAPI webhook adapter & event normalizer
├── infrastructure/
│   ├── docker/                # Service Dockerfiles
│   └── scripts/               # Local PowerShell helpers & call simulator script
├── docs/                      # Architecture, API, telephony readiness & setup guides
├── docker-compose.yml         # Local PostgreSQL 16 & Redis 7
└── README.md
```

## Quick Start (Windows / PowerShell)

1. **Configure environment**
   ```powershell
   Copy-Item .env.example .env
   ```
   > On Windows, prefer `127.0.0.1` instead of `localhost` for `DJANGO_INTERNAL_BASE_URL`, `POSTGRES_HOST`, and `REDIS_URL` to avoid IPv6 fallback delays.

2. **Start PostgreSQL and Redis**
   ```powershell
   docker compose up -d postgres redis
   ```

3. **Run Django Core (Daphne ASGI on `http://127.0.0.1:8000`)**
   ```powershell
   cd backend/django_core
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements/dev.txt
   python manage.py migrate
   python -m daphne -b 127.0.0.1 -p 8000 config.asgi:application
   ```
   > Restart Daphne whenever you pull code changes or run migrations — it does not auto-reload like `runserver`.

4. **Seed Dummy Enquiry Data (optional, development only, repeatable)**
   ```powershell
   python manage.py seed_demo_data
   ```
   Creates `5` demo users, `6` pipelines, `72` realistic fictional enquiries, and `110` historical inbound/outbound call logs — all tagged `is_demo=True`. Rerunning creates zero duplicates.
   - Demo login password: `DemoPass!2026`
   - Accounts: `demo.admin@example.com`, `demo.manager@example.com`, `demo.rep1@example.com`, `demo.rep2@example.com`, `demo.rep3@example.com`

5. **Run FastAPI Call Gateway (`http://127.0.0.1:8001/docs`)**
   ```powershell
   cd services/call_gateway
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements/dev.txt
   $env:GATEWAY_ENABLE_MOCK_EVENTS="true"
   uvicorn app.main:app --host 127.0.0.1 --port 8001
   ```

6. **Run React Web App (`http://localhost:5173`)**
   ```powershell
   cd frontend/web
   npm install
   npm run dev
   ```

## Running the Call Simulator

1. Sign in as `demo.admin@example.com` or `demo.manager@example.com`.
2. Open **Call Simulator** (`/simulator`) in the sidebar.
3. Choose **Existing Lead** (optionally filter by pipeline/source) or **Unknown Caller** (enter any E.164 phone number).
4. Click **Simulate Incoming Call**. Events flow through the real `FastAPI → Django → PostgreSQL → Redis Channels → WebSocket → React` pipeline.
5. Switch to **Sales Call Console** (`/console`) to Accept, Reject, End Call, inspect pipeline history, or click **Create Lead** for unknown callers.

## Running Tests

```powershell
# Django (with PostgreSQL & Redis running)
cd backend/django_core
python manage.py test apps

# FastAPI
cd services/call_gateway
pytest -v

# React + Production Build
cd frontend/web
npm test
npm run build
```

## Mock Telephony Limitations & Real Integration Requirements

The included **mock simulator is not a real telephone integration**. Ordinary web browsers cannot detect incoming Android/iOS SIM calls.

To handle real-world incoming calls, CallerIQ requires one of:
- **Cloud Telephony / PBX Webhooks:** Connect a provider adapter (Twilio, Exotel, Plivo, or Vonage — extension points exist in `services/call_gateway`) that sends signed HTTPS webhooks to FastAPI with verified provider credentials.
- **Android Companion App:** A native Android app with appropriate OS call-state permissions that posts authenticated incoming-call events to FastAPI.

See [docs/architecture/telephony-readiness.md](docs/architecture/telephony-readiness.md) and [docs/development/setup.md](docs/development/setup.md) for detailed guides.
