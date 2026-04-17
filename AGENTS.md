# SmartSeason Field Monitoring System

Django REST Framework backend + (future) frontend for monitoring agricultural fields.

## Architecture

- **Backend:** Django 5.x + DRF — lives in `backend/` (to be scaffolded at `backend/smartseason/`)
- **Frontend:** (planned) — lives in `frontend/`
- **Full backend spec:** [backend/smartseason_backend_plan.md](backend/smartseason_backend_plan.md)

## Backend Quick Reference

### Project layout (target structure)
```
backend/smartseason/
├── config/settings/{base,development,production}.py
├── apps/accounts/      # Users, JWT auth, role system
├── apps/fields/        # Core domain: Field model, status + stage services
├── apps/updates/       # Immutable FieldUpdate log
└── apps/dashboard/     # Read-only aggregation views
```

### Stack
| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| Framework | Django 5.x |
| API | DRF 3.15+ |
| DB | PostgreSQL 15+ |
| Auth | `djangorestframework-simplejwt` (JWT, 60 min access / 7 day refresh) |
| Config | `python-decouple` (reads `.env`) |
| Testing | `pytest` + `pytest-django` + `factory_boy` |

### Running / testing
```bash
# Run all tests
pytest --ds=config.settings.development -v

# Seed demo data
python manage.py seed_demo
```

- Backend runs at **http://localhost:8000/**
- Never start servers automatically — ask the user to run them.

### Key domain rules (enforce everywhere)
1. **Status is computed, never stored.** `Field.status` is a `@property` delegating to `FieldStatusService.compute_status()`. Do not add a `status` DB column.
2. **Stage transitions are strictly linear:** `planted → growing → ready → harvested`. Skipping or reversing raises `ValidationError`. All transitions go through `StageTransitionService.apply_update()` which is atomic.
3. **Updates are immutable and append-only.** The `updates` app exposes a **read-only** API. Updates are created exclusively via `POST /fields/{id}/update-stage/`.
4. **Role system:** Two roles — `admin` (full access) and `agent` (own assigned fields only). Enforced by custom `IsAdminRole`, `IsAgentRole`, `IsAdminOrReadOwn` permission classes.

### API base URL
All endpoints are prefixed `/api/v1/`. See [backend/smartseason_backend_plan.md §6](backend/smartseason_backend_plan.md#6-api-structure) for full endpoint table.

### Auth
- `POST /api/v1/auth/login/` → `{ access, refresh, user }` — login with **email** (not username)
- `POST /api/v1/auth/token/refresh/` — refresh access token
- `POST /api/v1/auth/logout/` — blacklists refresh token

### Settings
`AUTH_USER_MODEL = "accounts.User"` — always use `settings.AUTH_USER_MODEL` in ForeignKey definitions, never hard-code `"accounts.User"`.
Database and secrets are loaded from `.env` via `python-decouple`. Copy `.env.example` to `.env` before running.

### Test conventions
- Tests live in `apps/<app>/tests/`
- Fixtures and factories are defined in the root `conftest.py`
- Use `factory_boy` for model factories; use `admin_client`/`agent_client` fixtures for authenticated API calls
- Full test checklist: [backend/smartseason_backend_plan.md §11](backend/smartseason_backend_plan.md#11-test-suite)

### Demo credentials (after `seed_demo`)
| Role | Email | Password |
|---|---|---|
| Admin | admin@smartseason.com | Admin@1234 |
| Agent | agent1@smartseason.com | Agent@1234 |
| Agent | agent2@smartseason.com | Agent@1234 |
