# Architecture Decision Records (ADRs)

## ADR-001: Separate Django Core and FastAPI Call Gateway

**Status:** Accepted

**Context:**
CallerIQ handles both complex CRM domain workflows (leads, pipelines, authentication, admin) and high-volume, provider-specific telephony webhooks with strict schema validation.

**Decision:**
Use Django + DRF + Channels as the sole owner of the CRM domain and database, and place telephony webhook ingestion/normalization in a stateless FastAPI service.

**Consequences:**
- Provider-specific churn stays isolated in `services/call_gateway`.
- Zero duplicated domain models or dual-database consistency issues.
- Slightly more local setup overhead (two Python services instead of one).

---

## ADR-002: PostgreSQL as the Sole Business Database

**Status:** Accepted

**Decision:**
Select PostgreSQL 16 as the primary database, managed exclusively through Django migrations.

**Rationale:**
- Strong relational integrity for leads, contacts, pipelines, call logs, and activities.
- Excellent indexing support for fast caller ID phone lookups and audit histories.
- Production-ready JSONB and full-text search capabilities when needed in later stages.

---

## ADR-003: Redis for Real-Time Channel Layer

**Status:** Accepted

**Decision:**
Use Redis 7 as the backing store for Django Channels (`channels-redis`).

**Rationale:**
- Enables multi-worker WebSocket fan-out for incoming call screen-pops.
- Low-latency pub/sub well suited for ephemeral call-state notifications.
- Cleanly decoupled from transactional CRM persistence in PostgreSQL.

---

## ADR-004: Internal Token Authentication (FastAPI → Django)

**Status:** Accepted

**Decision:**
Authenticate internal calls from `call_gateway` to `django_core` with a shared secret passed via the `X-Internal-Service-Token` header and verified using `hmac.compare_digest`.

**Rationale:**
- Simple, explicit, auditable service boundary for Stage 01+.
- Can be upgraded to mTLS or signed short-lived JWTs in production deployments without changing the forwarding interface (`DjangoEventClient`).

---

## ADR-005: Opt-In Local Fallbacks for Environments Without Docker

**Status:** Accepted

**Decision:**
Default to PostgreSQL and Redis in all base/production configs, while allowing explicit opt-in environment flags (`DJANGO_USE_SQLITE_FALLBACK=true`, `DJANGO_USE_INMEMORY_CHANNELS=true`) in `config.settings.development`.

**Rationale:**
- Contributors without Docker Desktop can still run Django checks, tests, and local UI integration.
- Production settings strictly forbid fallback databases and insecure defaults.
