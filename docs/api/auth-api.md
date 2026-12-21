# CallerIQ — Authentication & RBAC API Reference (Stage 03)

## Authentication Endpoints

| Method | Path | Auth | Throttle | Description |
| --- | --- | --- | --- | --- |
| `POST` | `/api/v1/auth/login/` | Public | `10/min` | Email + password login returning JWT `access`, `refresh`, and `user` |
| `POST` | `/api/v1/auth/token/refresh/` | Public | `30/min` | Rotates refresh token and issues new access token |
| `POST` | `/api/v1/auth/logout/` | JWT | — | Blacklists the provided `refresh` token |
| `GET` | `/api/v1/auth/me/` | JWT | — | Returns the authenticated user's profile |
| `POST` | `/api/v1/auth/change-password/` | JWT | `10/min` | Validates current password and updates to a new strong password |

## User & Representative Management

| Method | Path | Allowed Roles | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/users/` | `ADMIN`, `MANAGER` (reps only) | Paginated user listing with search/role filters |
| `POST` | `/api/v1/users/` | `ADMIN` | Create user account (email unique, phone normalized) |
| `GET` | `/api/v1/users/{id}/` | `ADMIN`, `MANAGER` (reps only) | Retrieve user profile |
| `PATCH` | `/api/v1/users/{id}/` | `ADMIN` | Update profile/role (self role change blocked) |
| `PATCH` | `/api/v1/users/{id}/status/` | `ADMIN` | Activate/deactivate user (self deactivation blocked) |
| `GET` | `/api/v1/representatives/` | `ADMIN`, `MANAGER` | Sales reps with `assigned_lead_count` |

## Role Permission Matrix

| Capability | ADMIN | MANAGER | SALES_REP |
| --- | :---: | :---: | :---: |
| Manage users (`POST`/`PATCH`/status) | Yes | No | No |
| View sales representatives | Yes | Yes | No |
| View all leads & calls | Yes | Yes | No (assigned/own only) |
| View another rep's lead/activity by ID | Yes | Yes | **403 Forbidden** |
| View own profile (`/auth/me/`) | Yes | Yes | Yes |
