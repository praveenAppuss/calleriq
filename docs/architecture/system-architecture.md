# CallerIQ — System Architecture

## Overview

CallerIQ is a modular monorepo designed for real-time caller identification and CRM screen-pops. Each runtime component has a single, clear responsibility so the system remains maintainable and independently deployable as features evolve.

## Component Responsibilities

```mermaid
flowchart LR
    TEL["Telephony Provider<br/>(Future Stage)"] -->|Webhook POST| GW["FastAPI Call Gateway<br/>(services/call_gateway)"]
    GW -->|"POST /api/v1/calls/internal/events/<br/>X-Internal-Service-Token"| DJ["Django Core Backend<br/>(backend/django_core)"]
    DJ <-->|SQL| PG[("PostgreSQL<br/>Sole Business DB")]
    DJ <-->|Channel Layer| RD[("Redis<br/>Pub/Sub & Channels")]
    RD <-->|WebSocket| FE["React Web Client<br/>(frontend/web)"]
    FE <-->|REST API + JWT| DJ
```

### 1. Django Core (`backend/django_core`)
- **Sole owner** of the PostgreSQL business database and schema migrations.
- Owns domain logic: `accounts`, `leads`, `pipelines`, `calls`, `activities`, `realtime`, and `common`.
- Exposes authenticated REST endpoints via Django REST Framework and SimpleJWT.
- Serves WebSocket connections via Django Channels and Daphne.

### 2. Call Gateway (`services/call_gateway`)
- Stateless FastAPI microservice responsible for telephony provider webhooks.
- Uses a `TelephonyProviderAdapter` interface to verify signatures and translate provider-specific payloads into `NormalizedCallEvent`.
- Supports canonical lifecycle event types:
  - `incoming_call`
  - `outgoing_call`
  - `call_answered`
  - `call_completed`
  - `call_failed`
- Does **not** own a database or duplicate lead/CRM logic.

### 3. React Web Client (`frontend/web`)
- Built with React, Vite, Tailwind CSS, Redux Toolkit, React Router, Lucide React, and Axios.
- Provides the CRM workspace, lead management UI, call history, and future real-time incoming call screen-pop overlay.

### 4. Backing Services
- **PostgreSQL 16**: Primary transactional database owned exclusively by Django.
- **Redis 7**: Django Channels layer for real-time event fan-out across ASGI workers.

## Event Flow (Target Architecture)

1. A telephony provider sends a webhook to `POST /api/v1/webhooks/{provider}` on FastAPI.
2. FastAPI validates the webhook signature via the provider adapter and produces a `NormalizedCallEvent`.
3. FastAPI forwards the normalized event to Django using `HttpDjangoEventClient` with the `X-Internal-Service-Token` header.
4. Django validates the internal token using constant-time comparison (`HasInternalServiceToken`), persists the event, resolves the matching lead by phone number, and publishes a screen-pop message to Redis.
5. Django Channels broadcasts the update over WebSockets to the relevant connected sales representative(s).

## Database Schema & Relationships (Stage 02)

```mermaid
erDiagram
    PIPELINE ||--o{ LEAD : "contains (PROTECT)"
    USER ||--o{ LEAD : "assigned_to (SET_NULL)"
    LEAD ||--o{ LEAD_ACTIVITY : "tracks (CASCADE)"
    USER ||--o{ LEAD_ACTIVITY : "performed_by (SET_NULL)"
    LEAD ||--o{ CALL_LOG : "matches (SET_NULL)"
    USER ||--o{ CALL_LOG : "representative (SET_NULL)"
```

- **Custom User (`accounts_user`)**: UUID primary key, unique lowercased email (`USERNAME_FIELD = "email"`), optional international `phone_number`, CRM roles (`ADMIN`, `MANAGER`, `SALES_REP`).
- **Pipeline (`pipelines_pipeline`)**: UUID primary key, unique `name`, `source_type` (`WEBINAR`, `SEMINAR`, `META_ADS`, `COLLEGE_DATA`, `REFERRAL`, `WEBSITE`, `OTHER`). Deleting a pipeline with existing leads is blocked via `PROTECT`.
- **Lead (`leads_lead`)**: UUID primary key, international phone normalization into E.164 (`normalized_phone_number`), unique constraint preventing duplicate leads across formatting differences.
- **LeadActivity (`activities_lead_activity`)**: Immutable timeline entries (`NOTE`, `STATUS_CHANGE`, `PIPELINE_UPDATE`, `ASSIGNMENT`, `CALL`, `OTHER`).
- **CallLog (`calls_call_log`)**: Nullable `lead` and `representative` to support unknown callers and unassigned calls. Unique constraint on `(provider, provider_call_id)` prevents duplicate provider events. `SET_NULL` prevents cascading deletion of call history.

## Security Boundaries

- **No shared DB access:** FastAPI never reads or writes PostgreSQL directly.
- **Constant-time internal auth:** Internal service tokens are verified with `hmac.compare_digest`.
- **Environment isolation:** Production Django settings refuse to boot with default keys, `DEBUG=True`, or wildcard CORS origins.
- **Dev endpoint isolation:** FastAPI's `/api/v1/dev/events/validate` route is omitted when `GATEWAY_ENV=production`.
