---
applyTo: "backend/**"
---

# Backend Coding Instructions

Follow the full plan at [backend/smartseason_backend_plan.md](../../backend/smartseason_backend_plan.md).

## Structure rules

- Business logic belongs in `<app>/services.py`. Views must not contain business logic.
- Custom permission classes belong in `<app>/permissions.py`.
- `dashboard` app has **no models**; it contains only views and services that aggregate across `fields` and `updates`.
- Settings are split: `config/settings/base.py`, `development.py`, `production.py`. All env vars via `python-decouple`.

## Model rules

- Always use `settings.AUTH_USER_MODEL` (never `"accounts.User"`) in FK definitions.
- `Field.status` is a computed `@property` — do not create a `status` database column.
- `FieldUpdate` records are never edited or deleted. Create only via `StageTransitionService.apply_update()`.

## API rules

- All endpoints under `/api/v1/`.
- The `updates` router must not expose `create`, `update`, or `destroy` actions — read-only.
- Stage changes (via `POST /fields/{id}/update-stage/`) must call `StageTransitionService.apply_update()` inside the view action, not inline logic.
- Login uses **email**, not username. The `User` model sets `USERNAME_FIELD = "email"`.

## Testing rules

- Use `pytest` — never `manage.py test`.
- Run with `pytest --ds=config.settings.development -v`.
- Use `factory_boy` factories for all test data — no raw `Model.objects.create()` in tests.
- Every new view action needs at least: one test for the permitted role and one for the forbidden role (403).
