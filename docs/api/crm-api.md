# CallerIQ — CRM Core REST API Reference (Stage 02)

Base URL (local development): `http://localhost:8000/api/v1`

Interactive OpenAPI 3.0 Documentation:
- Schema JSON/YAML: `GET /api/schema/`
- Swagger UI: `GET /api/docs/`

## Authentication

All business data endpoints require a valid JWT Bearer token (`Authorization: Bearer <token>`).  
Health check (`GET /api/v1/health/`) is intentionally public.

## Pagination Envelope

All list endpoints return:

```json
{
  "count": 22,
  "next": "http://localhost:8000/api/v1/leads/?page=2",
  "previous": null,
  "page": 1,
  "page_size": 20,
  "results": []
}
```

## Error Envelope

```json
{
  "error": {
    "status_code": 401,
    "message": "Authentication credentials were not provided.",
    "details": {}
  }
}
```

## Endpoints

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/health/` | Public | Service & database connectivity check |
| `GET` | `/api/v1/leads/` | JWT | Paginated leads list (`status`, `pipeline`, `assigned_to`, `phone`, `search`, `ordering`) |
| `GET` | `/api/v1/leads/{id}/` | JWT | Detailed lead profile with `activity_count` and `call_count` |
| `GET` | `/api/v1/leads/{id}/activities/` | JWT | Chronological lead activity timeline (`activity_type` filter) |
| `GET` | `/api/v1/pipelines/` | JWT | Paginated pipelines list with `lead_count` (`source_type`, `is_active`, `search`) |
| `GET` | `/api/v1/calls/` | JWT | Paginated call history (`direction`, `status`, `provider`, `lead`, `representative`, `unknown_only`, `phone`) |

## Sample Response — `GET /api/v1/leads/{id}/`

```json
{
  "id": "b7c0d2f0-1a2b-4c3d-8e9f-001122334455",
  "full_name": "Demo Lead 01 - Ananya Nair",
  "phone_number": "+919876500101",
  "normalized_phone_number": "+919876500101",
  "email": "ananya.demo01@example.com",
  "location": "Kochi, IN",
  "father_name": "Suresh Nair",
  "mother_name": "Latha Nair",
  "pipeline": {
    "id": "a1b2c3d4-0000-4000-8000-000000000001",
    "name": "[DEMO] Webinar Signups",
    "source_type": "WEBINAR",
    "is_active": true
  },
  "assigned_to": {
    "id": "u1b2c3d4-0000-4000-8000-000000000001",
    "full_name": "Rahul Menon",
    "email": "demo.rep1@example.com",
    "role": "SALES_REP",
    "is_active": true
  },
  "status": "NEW",
  "notes": "[DEMO] Synthetic record created by seed_demo_data.",
  "activity_count": 2,
  "call_count": 1,
  "created_at": "2026-12-21T12:00:00Z",
  "updated_at": "2026-12-21T12:00:00Z"
}
```
