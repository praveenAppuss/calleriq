# CallerIQ — Call Gateway (FastAPI)

Stateless telephony webhook adapter, event normalizer, and secure forwarder to Django Core.
It intentionally does **not** own a database or duplicate CRM domain logic.

## Quick Start (Local)

```powershell
cd services/call_gateway
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements/dev.txt
uvicorn app.main:app --reload --port 8001
```

## Endpoints

- Health: `GET http://localhost:8001/api/v1/health`
- OpenAPI Docs: `http://localhost:8001/docs`
- Webhook scaffold: `POST /api/v1/webhooks/{provider}` (returns `501` in Stage 01)
- Dev-only validation: `POST /api/v1/dev/events/validate` (disabled when `GATEWAY_ENV=production`)
