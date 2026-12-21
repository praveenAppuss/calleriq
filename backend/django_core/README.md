# CallerIQ — Django Core Backend

Sole owner of the CallerIQ business database (PostgreSQL), CRM domain logic, authentication (SimpleJWT), and WebSocket broadcasting (Django Channels + Redis).

## Quick Start (Local)

```powershell
cd backend/django_core
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements/dev.txt

# With Docker (PostgreSQL + Redis)
python manage.py migrate
python manage.py runserver 8000

# Fallback without Docker (SQLite + in-memory channel layer)
$env:DJANGO_USE_SQLITE_FALLBACK="true"
$env:DJANGO_USE_INMEMORY_CHANNELS="true"
python manage.py migrate
python manage.py runserver 8000
```

## Health Endpoint

- `GET http://localhost:8000/api/v1/health/`
