# Contributing to CallerIQ

Thank you for contributing to **CallerIQ**. This document outlines our repository standards, branching workflow, commit conventions, and quality expectations.

## Branch Conventions

- `main`: Stable integration branch. All merges must pass automated checks.
- `feat/<short-description>`: New features or capabilities (e.g., `feat/lead-crud-api`).
- `fix/<short-description>`: Bug fixes (e.g., `fix/ws-reconnect-backoff`).
- `chore/<short-description>`: Tooling, dependencies, CI, or maintenance tasks.
- `docs/<short-description>`: Documentation updates only.
- `refactor/<short-description>`: Code improvements without behavioral change.
- `test/<short-description>`: Adding or updating tests.

## Commit Conventions

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<optional scope>): <imperative summary>
```

Examples:
- `feat(leads): add phone number normalization serializer`
- `fix(gateway): validate E.164 format on incoming call events`
- `chore(docker): add health checks for PostgreSQL and Redis`
- `docs(architecture): document FastAPI-to-Django event contract`

Guidelines:
- Keep commits focused, atomic, and meaningful.
- Never commit secrets, `.env` files, virtual environments, or build artifacts.
- Never force push to `main`.

## Development Standards

### Python (Django & FastAPI)
- Follow PEP 8 and use clear type hints where practical.
- Keep `backend/django_core` as the sole owner of business logic and the PostgreSQL schema.
- Keep `services/call_gateway` focused on webhook validation, normalization, and forwarding to Django.
- Run tests before opening a pull request.

### JavaScript / React
- Use functional components and hooks.
- Keep API calls centralized under `src/services/`.
- Reuse design system primitives from `src/components/ui/`.
- Do not hardcode backend URLs; use `import.meta.env.VITE_*`.
- Ensure `npm run build` succeeds cleanly.

## Security Checklist

- No hardcoded credentials or API keys in source files.
- No wildcard (`*`) CORS origins in production settings.
- All environment variables documented in `.env.example`.
- Internal service endpoints authenticated with `X-Internal-Service-Token`.
