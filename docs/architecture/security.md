# CallerIQ — Authentication & Security Architecture

## JWT Token Lifecycle

- **Access token**: Short-lived (default `30` min via `JWT_ACCESS_TOKEN_MINUTES`). Stored strictly in **memory** in the React client (never written to `localStorage`).
- **Refresh token**: Default `7` days (`JWT_REFRESH_TOKEN_DAYS`) with `ROTATE_REFRESH_TOKENS = True` and `BLACKLIST_AFTER_ROTATION = True`. Old refresh tokens are immediately invalidated on refresh and logout.
- **Refresh token storage trade-off**: The Stage 03 SPA stores the refresh token in `sessionStorage` so tab refreshes preserve the session while limiting persistence to the current tab. For same-site HTTPS production deployments, migrating refresh tokens to `HttpOnly; Secure; SameSite=Lax` cookies is recommended for stronger XSS isolation.

## Backend Enforcement

- Authorization is enforced exclusively on the Django backend via reusable DRF permission classes (`IsAdmin`, `IsAdminOrManager`, `IsSalesRepOrAbove`, `CanAccessLeadObject`, `CanAccessCallObject`).
- Querysets for `LeadListView` and `CallLogListView` filter records by `assigned_to` / `representative` for `SALES_REP` users.
- Direct UUID lookups for another rep's lead or activities return `403 Forbidden`.
- Users cannot escalate their own role or deactivate their own account.

## Hardening Controls

- `ScopedRateThrottle` limits login (`10/min`), refresh (`30/min`), and password changes (`10/min`).
- Passwords are validated with Django's `AUTH_PASSWORD_VALIDATORS` and never serialized or logged.
- Internal service calls (`call_gateway` → `django_core`) remain protected by constant-time `X-Internal-Service-Token` checks.
