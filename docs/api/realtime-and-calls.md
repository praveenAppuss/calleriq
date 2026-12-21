# CallerIQ — Real-Time Call Gateway & Screen-Pop Guide (Stage 05)

## End-to-End Flow

```text
Mock Telephony Provider (simulate_call.py)
        │  POST /api/v1/webhooks/mock/incoming|outgoing|events/
        ▼
FastAPI Call Gateway (services/call_gateway, :8001)
  - MockTelephonyAdapter validates & normalizes phone to E.164
  - Forwards via X-Internal-Service-Token
        ▼
Django Core Backend (backend/django_core, :8000)
  - POST /api/v1/calls/internal/events/
  - Deduplicates via (provider, provider_event_id) in CallEvent
  - Identifies lead via indexed lookup (is_archived, normalized_phone_number)
  - Persists CallLog lifecycle & non-duplicate LeadActivity (CALL)
  - Dispatches scoped screen-pop event via Redis Channels
        ▼
Redis 7 (channel layer db/0, Django cache db/1)
  - `crm_supervisors` group (ADMIN / MANAGER) -> full authorized card
  - `rep_<user_id>` group (target SALES_REP) -> scoped/masked card
        ▼
React WebSocket Client (ws://localhost:8000/ws/calls/?token=<jwt>)
  - Redux `callsSlice` updates live CallerScreenPop & CallHistoryPage
```

## FastAPI Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/calls/health/` | Call webhook subsystem health & mock status |
| `POST` | `/api/v1/webhooks/mock/incoming/` | Simulate inbound call (dev/mock only) |
| `POST` | `/api/v1/webhooks/mock/outgoing/` | Simulate outbound call (dev/mock only) |
| `POST` | `/api/v1/webhooks/mock/events/` | Simulate lifecycle event (`incoming_call`, `call_answered`, `call_completed`, `call_failed`) |

*(Mock endpoints are automatically disabled when `GATEWAY_ENV=production` or `GATEWAY_ENABLE_MOCK_EVENTS=false`.)*

## Django Endpoints

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/v1/calls/internal/events/` | `X-Internal-Service-Token` | Internal event ingestion, deduplication & dispatch |
| `GET` | `/api/v1/calls/screen-pop/lookup/?phone=...` | JWT (`SALES_REP`+) | Least-privilege caller identification (masks phone & omits `lead_id` for cross-rep callers; returns `NEW_CALLER` for unknown numbers) |
| `WS` | `/ws/calls/?token=<jwt_access_token>` | JWT | Real-time screen-pop stream (`4401` on invalid/missing token) |

## WebSocket Event Format

```json
{
  "type": "call.event",
  "event_type": "incoming_call",
  "screen_pop": {
    "caller_type": "KNOWN_LEAD",
    "matched": true,
    "can_view_lead": true,
    "lead_id": "uuid",
    "caller_name": "Ananya Nair",
    "phone_number": "+919876500101",
    "location": "Kochi, IN",
    "pipeline_name": "[DEMO] Webinar Signups",
    "pipeline_source": "WEBINAR",
    "lead_status": "NEW",
    "assigned_rep_name": "Rahul Menon",
    "recent_call_summary": "INBOUND COMPLETED (120s)",
    "call": {
      "id": "uuid",
      "provider": "mock",
      "provider_call_id": "sim-abc123",
      "direction": "INBOUND",
      "status": "RINGING"
    }
  }
}
```

## Mock Call Simulator Usage

With PostgreSQL, Redis, Django (`8000`), FastAPI (`8001`), and React (`5173`) running:

```powershell
# Known incoming lead
python infrastructure/scripts/simulate_call.py incoming --phone +919876500101 --rep demo.rep1@example.com

# Unknown caller (NEW_CALLER)
python infrastructure/scripts/simulate_call.py unknown --phone +14155559988 --rep demo.rep1@example.com

# Outgoing call
python infrastructure/scripts/simulate_call.py outgoing --phone +14155550202 --rep demo.rep2@example.com

# Full lifecycle (incoming_call -> call_answered -> call_completed)
python infrastructure/scripts/simulate_call.py lifecycle --phone +919876500101 --rep demo.rep1@example.com

# Duplicate replay check
python infrastructure/scripts/simulate_call.py duplicate --phone +919876500101 --rep demo.rep1@example.com
```
