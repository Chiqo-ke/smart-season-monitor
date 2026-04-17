# SmartSeason Field Monitoring System — Django Backend Architecture Plan

## Table of Contents
1. [Project Structure](#1-project-structure)
2. [Technology Stack](#2-technology-stack)
3. [Django Apps & Responsibilities](#3-django-apps--responsibilities)
4. [Data Models](#4-data-models)
5. [Authentication & Authorization](#5-authentication--authorization)
6. [API Structure](#6-api-structure)
7. [Business Logic Layer](#7-business-logic-layer)
8. [Serializers](#8-serializers)
9. [Permissions](#9-permissions)
10. [Configuration & Settings](#10-configuration--settings)
11. [Test Suite](#11-test-suite)

---

## 1. Project Structure

```
smartseason/
├── manage.py
├── requirements.txt
├── .env.example
├── README.md
│
├── config/                        # Django project config
│   ├── __init__.py
│   ├── settings/
│   │   ├── base.py
│   │   ├── development.py
│   │   └── production.py
│   ├── urls.py
│   └── wsgi.py
│
├── apps/
│   ├── accounts/                  # User management & auth
│   │   ├── migrations/
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   ├── permissions.py
│   │   └── tests/
│   │       ├── test_models.py
│   │       ├── test_views.py
│   │       └── test_serializers.py
│   │
│   ├── fields/                    # Field management core
│   │   ├── migrations/
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   ├── services.py            # Business logic (status computation, etc.)
│   │   ├── permissions.py
│   │   └── tests/
│   │       ├── test_models.py
│   │       ├── test_views.py
│   │       ├── test_services.py
│   │       └── test_serializers.py
│   │
│   ├── updates/                   # Field update logs & observations
│   │   ├── migrations/
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests/
│   │       ├── test_models.py
│   │       └── test_views.py
│   │
│   └── dashboard/                 # Aggregated data for dashboards
│       ├── views.py
│       ├── urls.py
│       ├── services.py            # Aggregation queries
│       └── tests/
│           └── test_views.py
```

---

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| Framework | Django 5.x |
| API Layer | Django REST Framework (DRF) 3.15+ |
| Database | PostgreSQL 15+ |
| Authentication | JWT via `djangorestframework-simplejwt` |
| Env Config | `python-decouple` |
| CORS | `django-cors-headers` |
| Testing | `pytest`, `pytest-django`, `factory_boy` |
| Code Quality | `flake8`, `black` |

**`requirements.txt`:**
```
Django>=5.0
djangorestframework>=3.15
djangorestframework-simplejwt>=5.3
django-cors-headers>=4.3
psycopg2-binary>=2.9
python-decouple>=3.8
pytest>=8.0
pytest-django>=4.8
factory-boy>=3.3
```

---

## 3. Django Apps & Responsibilities

### `accounts`
Handles everything to do with users:
- Custom `User` model extending `AbstractUser`
- Role definitions (Admin / Field Agent)
- JWT login, token refresh, and logout endpoints

### `fields`
The core domain app:
- `Field` model and lifecycle management
- Status computation logic (Active / At Risk / Completed)
- Field-to-agent assignment
- All CRUD for fields with role-based access

### `updates`
Tracks activity on fields:
- `FieldUpdate` model storing stage changes and notes
- Immutable log — records are never deleted, only added
- Timestamps all changes for audit trail

### `dashboard`
Read-only aggregation layer:
- Admin dashboard: all fields, summary statistics
- Agent dashboard: assigned fields only
- No models of its own — queries across `fields` and `updates`

---

## 4. Data Models

### 4.1 `accounts.User`
```python
class Role(models.TextChoices):
    ADMIN = "admin", "Admin"
    AGENT = "agent", "Field Agent"

class User(AbstractUser):
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.AGENT)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "role"]

    class Meta:
        db_table = "accounts_user"

    @property
    def is_admin(self):
        return self.role == Role.ADMIN

    @property
    def is_agent(self):
        return self.role == Role.AGENT
```

### 4.2 `fields.Field`
```python
class Stage(models.TextChoices):
    PLANTED    = "planted",   "Planted"
    GROWING    = "growing",   "Growing"
    READY      = "ready",     "Ready"
    HARVESTED  = "harvested", "Harvested"

class Field(models.Model):
    name         = models.CharField(max_length=255)
    crop_type    = models.CharField(max_length=100)
    planting_date = models.DateField()
    stage        = models.CharField(max_length=20, choices=Stage.choices, default=Stage.PLANTED)
    assigned_to  = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_fields",
        limit_choices_to={"role": "agent"},
    )
    created_by   = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_fields",
    )
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "fields_field"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.crop_type})"

    @property
    def status(self):
        """Computed field status — see Business Logic section."""
        from .services import FieldStatusService
        return FieldStatusService.compute_status(self)
```

### 4.3 `updates.FieldUpdate`
```python
class FieldUpdate(models.Model):
    field      = models.ForeignKey(
        "fields.Field",
        on_delete=models.CASCADE,
        related_name="updates",
    )
    agent      = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="field_updates",
    )
    stage      = models.CharField(max_length=20, choices=Stage.choices)
    notes      = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "updates_fieldupdate"
        ordering = ["-created_at"]
```

---

## 5. Authentication & Authorization

### JWT Setup (`simplejwt`)
- **Access token lifetime:** 60 minutes
- **Refresh token lifetime:** 7 days
- Tokens are stateless — no database sessions

### Role System
Two roles, enforced at the permission layer:
- `Admin` — full access to all fields, all agents, all updates
- `Agent` — read/write access only to their own assigned fields

### Custom Permission Classes (defined in each app's `permissions.py`)

```python
# accounts/permissions.py

class IsAdminRole(BasePermission):
    """Allow access only to users with role=admin."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_admin

class IsAgentRole(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_agent

class IsAdminOrReadOwn(BasePermission):
    """Admin: full access. Agent: access only to own assigned fields."""
    def has_object_permission(self, request, view, obj):
        if request.user.is_admin:
            return True
        return obj.assigned_to == request.user
```

---

## 6. API Structure

Base URL prefix: `/api/v1/`

### 6.1 Authentication — `/api/v1/auth/`

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/auth/login/` | Obtain JWT access + refresh tokens | Public |
| POST | `/auth/token/refresh/` | Refresh access token | Public |
| POST | `/auth/logout/` | Blacklist refresh token | Authenticated |

**Request — Login:**
```json
{ "email": "admin@smartseason.com", "password": "secret123" }
```
**Response:**
```json
{
  "access": "<jwt_access_token>",
  "refresh": "<jwt_refresh_token>",
  "user": { "id": 1, "email": "admin@smartseason.com", "role": "admin", "full_name": "Admin User" }
}
```

---

### 6.2 User Management — `/api/v1/users/`

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/users/` | List all users | Admin only |
| POST | `/users/` | Create a new user | Admin only |
| GET | `/users/{id}/` | Retrieve a user | Admin only |
| PATCH | `/users/{id}/` | Update user (role, name, etc.) | Admin only |
| DELETE | `/users/{id}/` | Deactivate a user | Admin only |
| GET | `/users/me/` | Retrieve own profile | Any authenticated |

**User Create Request Body:**
```json
{
  "email": "agent@smartseason.com",
  "username": "agent_jane",
  "first_name": "Jane",
  "last_name": "Doe",
  "role": "agent",
  "password": "securepass"
}
```

---

### 6.3 Fields — `/api/v1/fields/`

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/fields/` | List fields | Admin: all / Agent: own assigned |
| POST | `/fields/` | Create a new field | Admin only |
| GET | `/fields/{id}/` | Retrieve a field | Admin: any / Agent: own only |
| PATCH | `/fields/{id}/` | Update field metadata | Admin only |
| DELETE | `/fields/{id}/` | Delete a field | Admin only |
| POST | `/fields/{id}/assign/` | Assign/reassign field to agent | Admin only |
| POST | `/fields/{id}/update-stage/` | Update stage and add observation | Agent (own field) |

**Field Create Request Body:**
```json
{
  "name": "North Block A",
  "crop_type": "Maize",
  "planting_date": "2026-03-01",
  "stage": "planted",
  "assigned_to": 3
}
```

**Field Response Body:**
```json
{
  "id": 1,
  "name": "North Block A",
  "crop_type": "Maize",
  "planting_date": "2026-03-01",
  "stage": "planted",
  "status": "active",
  "assigned_to": {
    "id": 3,
    "full_name": "Jane Doe",
    "email": "jane@smartseason.com"
  },
  "created_by": { "id": 1, "full_name": "Admin User" },
  "latest_update": null,
  "created_at": "2026-04-01T08:00:00Z",
  "updated_at": "2026-04-01T08:00:00Z"
}
```

**Assign Agent Request Body (`POST /fields/{id}/assign/`):**
```json
{ "agent_id": 5 }
```

**Update Stage Request Body (`POST /fields/{id}/update-stage/`):**
```json
{
  "stage": "growing",
  "notes": "Seedlings emerged, about 80% germination rate."
}
```

---

### 6.4 Field Updates — `/api/v1/updates/`

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/updates/` | List all updates | Admin: all / Agent: own updates |
| GET | `/updates/?field={id}` | Filter updates by field | Admin: any / Agent: own only |
| GET | `/updates/{id}/` | Retrieve single update | Admin: any / Agent: own only |

> **Note:** Updates are created only via `POST /fields/{id}/update-stage/`. The updates app exposes a read-only log endpoint. This enforces proper business logic (field stage is always kept in sync with updates).

**Update Response Body:**
```json
{
  "id": 12,
  "field": { "id": 1, "name": "North Block A" },
  "agent": { "id": 3, "full_name": "Jane Doe" },
  "stage": "growing",
  "notes": "Seedlings emerged.",
  "created_at": "2026-04-10T11:30:00Z"
}
```

---

### 6.5 Dashboard — `/api/v1/dashboard/`

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/dashboard/` | Role-aware summary dashboard | Any authenticated |
| GET | `/dashboard/agents/` | Per-agent field breakdown | Admin only |

**Admin Dashboard Response:**
```json
{
  "role": "admin",
  "summary": {
    "total_fields": 24,
    "total_agents": 6,
    "status_breakdown": {
      "active": 15,
      "at_risk": 5,
      "completed": 4
    },
    "stage_breakdown": {
      "planted": 8,
      "growing": 10,
      "ready": 2,
      "harvested": 4
    },
    "unassigned_fields": 3,
    "fields_updated_today": 7
  },
  "recent_updates": [ ...last 10 updates across all fields... ]
}
```

**Agent Dashboard Response:**
```json
{
  "role": "agent",
  "summary": {
    "total_assigned": 4,
    "status_breakdown": {
      "active": 2,
      "at_risk": 1,
      "completed": 1
    },
    "stage_breakdown": {
      "planted": 1,
      "growing": 2,
      "ready": 0,
      "harvested": 1
    }
  },
  "fields": [ ...full list of assigned fields with status... ],
  "recent_updates": [ ...last 10 updates by this agent... ]
}
```

---

## 7. Business Logic Layer

### 7.1 Field Status Service (`fields/services.py`)

This is the core business logic component. Status is **computed dynamically** — it is never stored in the database. It derives from the field's stage, planting date, and update history.

```python
# fields/services.py

from datetime import date, timedelta
from .models import Stage

class FieldStatus:
    ACTIVE    = "active"
    AT_RISK   = "at_risk"
    COMPLETED = "completed"

class FieldStatusService:

    # Thresholds (days since planting)
    MAX_DAYS_WITHOUT_UPDATE = 14     # Flag as at_risk if no update in 14 days
    OVERDUE_GROWING_DAYS    = 90     # Flag as at_risk if stuck in growing > 90 days
    OVERDUE_PLANTED_DAYS    = 21     # Flag as at_risk if no stage change after 21 days

    @classmethod
    def compute_status(cls, field) -> str:
        """
        Status rules (evaluated in order — first match wins):

        COMPLETED: field.stage == HARVESTED
        AT_RISK:
          - Field is assigned but has no updates in MAX_DAYS_WITHOUT_UPDATE days
          - Field is unassigned (no agent responsible)
          - Field has been in PLANTED stage for > OVERDUE_PLANTED_DAYS days
          - Field has been in GROWING stage for > OVERDUE_GROWING_DAYS days
          - Field is in READY stage for > 7 days (overdue harvest)
        ACTIVE: all other fields (assigned, updates recent, progressing normally)
        """
        if field.stage == Stage.HARVESTED:
            return FieldStatus.COMPLETED

        today = date.today()
        days_since_planting = (today - field.planting_date).days

        # Unassigned is always at risk
        if field.assigned_to is None:
            return FieldStatus.AT_RISK

        # Stage-specific overdue checks
        if field.stage == Stage.PLANTED and days_since_planting > cls.OVERDUE_PLANTED_DAYS:
            return FieldStatus.AT_RISK

        if field.stage == Stage.GROWING and days_since_planting > cls.OVERDUE_GROWING_DAYS:
            return FieldStatus.AT_RISK

        if field.stage == Stage.READY:
            # Check days stuck in READY
            latest_update = field.updates.order_by("-created_at").first()
            if latest_update:
                days_in_ready = (today - latest_update.created_at.date()).days
                if days_in_ready > 7:
                    return FieldStatus.AT_RISK

        # Check for stale updates (no activity in threshold window)
        latest_update = field.updates.order_by("-created_at").first()
        if latest_update:
            days_since_update = (today - latest_update.created_at.date()).days
            if days_since_update > cls.MAX_DAYS_WITHOUT_UPDATE:
                return FieldStatus.AT_RISK
        else:
            # Never been updated — check against planting date
            if days_since_planting > cls.MAX_DAYS_WITHOUT_UPDATE:
                return FieldStatus.AT_RISK

        return FieldStatus.ACTIVE
```

### 7.2 Stage Transition Service

Enforce that stage changes follow the valid lifecycle. Agents cannot skip or reverse stages.

```python
VALID_TRANSITIONS = {
    Stage.PLANTED:   [Stage.GROWING],
    Stage.GROWING:   [Stage.READY],
    Stage.READY:     [Stage.HARVESTED],
    Stage.HARVESTED: [],  # terminal
}

class StageTransitionService:

    @classmethod
    def validate_transition(cls, current_stage: str, new_stage: str) -> bool:
        return new_stage in VALID_TRANSITIONS.get(current_stage, [])

    @classmethod
    def apply_update(cls, field, agent, new_stage: str, notes: str) -> "FieldUpdate":
        """
        Atomically validate transition, create FieldUpdate, and advance field.stage.
        Raises ValidationError if transition is invalid.
        """
        from django.core.exceptions import ValidationError
        from updates.models import FieldUpdate

        if not cls.validate_transition(field.stage, new_stage):
            raise ValidationError(
                f"Cannot transition from '{field.stage}' to '{new_stage}'."
            )

        with transaction.atomic():
            update = FieldUpdate.objects.create(
                field=field, agent=agent, stage=new_stage, notes=notes
            )
            field.stage = new_stage
            field.save(update_fields=["stage", "updated_at"])

        return update
```

---

## 8. Serializers

### Key Serializer Patterns

**`fields/serializers.py`:**
```python
class AssignedUserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    class Meta:
        model = User
        fields = ["id", "email", "full_name"]
    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username

class FieldSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    assigned_to = AssignedUserSerializer(read_only=True)
    assigned_to_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role="agent"),
        source="assigned_to", write_only=True, required=False, allow_null=True
    )
    latest_update = serializers.SerializerMethodField()

    class Meta:
        model = Field
        fields = [
            "id", "name", "crop_type", "planting_date", "stage",
            "status", "assigned_to", "assigned_to_id",
            "latest_update", "created_at", "updated_at"
        ]
        read_only_fields = ["stage", "status", "created_at", "updated_at"]

    def get_status(self, obj):
        return obj.status

    def get_latest_update(self, obj):
        update = obj.updates.order_by("-created_at").first()
        if update:
            return FieldUpdateBriefSerializer(update).data
        return None

class FieldUpdateStageSerializer(serializers.Serializer):
    """Used for POST /fields/{id}/update-stage/"""
    stage = serializers.ChoiceField(choices=Stage.choices)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
```

---

## 9. Permissions Summary

| Endpoint Group | Admin | Agent |
|---|---|---|
| `POST /auth/login/` | ✅ | ✅ |
| `GET /users/` | ✅ | ❌ |
| `POST /users/` | ✅ | ❌ |
| `GET /users/me/` | ✅ | ✅ |
| `GET /fields/` | ✅ All | ✅ Assigned only |
| `POST /fields/` | ✅ | ❌ |
| `GET /fields/{id}/` | ✅ Any | ✅ Own only |
| `PATCH /fields/{id}/` | ✅ | ❌ |
| `DELETE /fields/{id}/` | ✅ | ❌ |
| `POST /fields/{id}/assign/` | ✅ | ❌ |
| `POST /fields/{id}/update-stage/` | ❌ | ✅ Own only |
| `GET /updates/` | ✅ All | ✅ Own only |
| `GET /dashboard/` | ✅ Admin view | ✅ Agent view |
| `GET /dashboard/agents/` | ✅ | ❌ |

---

## 10. Configuration & Settings

### `config/settings/base.py` (key sections)

```python
from decouple import config

INSTALLED_APPS = [
    ...
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "apps.accounts",
    "apps.fields",
    "apps.updates",
    "apps.dashboard",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    ...
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME":     config("DB_NAME"),
        "USER":     config("DB_USER"),
        "PASSWORD": config("DB_PASSWORD"),
        "HOST":     config("DB_HOST", default="localhost"),
        "PORT":     config("DB_PORT", default="5432"),
    }
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
}

from datetime import timedelta
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME":  timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS":  True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

AUTH_USER_MODEL = "accounts.User"
```

### `.env.example`
```
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DB_NAME=smartseason_db
DB_USER=smartseason_user
DB_PASSWORD=yourpassword
DB_HOST=localhost
DB_PORT=5432
CORS_ALLOWED_ORIGINS=http://localhost:3000
```

---

## 11. Test Suite

All tests live under `apps/<app>/tests/`. Run with:
```bash
pytest --ds=config.settings.development -v
```

### 11.1 Test Fixtures (`conftest.py` at project root)

```python
import pytest
from factory_boy import ...  # see factories below

@pytest.fixture
def admin_user(db):
    return UserFactory(role="admin")

@pytest.fixture
def agent_user(db):
    return UserFactory(role="agent")

@pytest.fixture
def another_agent(db):
    return UserFactory(role="agent")

@pytest.fixture
def field_assigned(db, agent_user, admin_user):
    return FieldFactory(assigned_to=agent_user, created_by=admin_user)

@pytest.fixture
def field_unassigned(db, admin_user):
    return FieldFactory(assigned_to=None, created_by=admin_user)

@pytest.fixture
def admin_client(admin_user):
    # Returns APIClient authenticated as admin
    ...

@pytest.fixture
def agent_client(agent_user):
    # Returns APIClient authenticated as agent
    ...
```

---

### 11.2 `accounts` Tests

**`test_models.py`**
- [ ] `test_user_role_defaults_to_agent` — New user without explicit role gets `agent`
- [ ] `test_is_admin_property_true_for_admin` — `admin_user.is_admin` returns `True`
- [ ] `test_is_admin_property_false_for_agent` — `agent_user.is_admin` returns `False`
- [ ] `test_email_is_unique_constraint` — Creating two users with same email raises `IntegrityError`
- [ ] `test_login_with_email_not_username` — `USERNAME_FIELD = "email"` is enforced

**`test_views.py` (auth endpoints)**
- [ ] `test_login_returns_access_and_refresh_tokens` — Valid credentials → 200 + tokens
- [ ] `test_login_returns_user_role_in_response` — Response contains `role` field
- [ ] `test_login_with_wrong_password_returns_401`
- [ ] `test_login_with_unknown_email_returns_401`
- [ ] `test_token_refresh_returns_new_access_token`
- [ ] `test_logout_blacklists_refresh_token`
- [ ] `test_using_blacklisted_token_after_logout_returns_401`
- [ ] `test_get_me_returns_own_profile`
- [ ] `test_get_me_unauthenticated_returns_401`
- [ ] `test_admin_can_list_all_users`
- [ ] `test_agent_cannot_list_users_returns_403`
- [ ] `test_admin_can_create_user`
- [ ] `test_admin_can_deactivate_user`

---

### 11.3 `fields` Tests

**`test_models.py`**
- [ ] `test_field_str_representation`
- [ ] `test_field_defaults_to_planted_stage`
- [ ] `test_planting_date_is_required`
- [ ] `test_assigned_to_only_accepts_agent_role` — Model `limit_choices_to` enforced at serializer level

**`test_services.py` — FieldStatusService**
- [ ] `test_harvested_field_is_completed`
- [ ] `test_unassigned_field_is_at_risk`
- [ ] `test_field_planted_over_21_days_with_no_update_is_at_risk`
- [ ] `test_field_growing_over_90_days_is_at_risk`
- [ ] `test_field_in_ready_over_7_days_is_at_risk`
- [ ] `test_field_with_recent_update_is_active`
- [ ] `test_field_with_no_update_in_14_days_is_at_risk`
- [ ] `test_field_just_planted_today_is_active`
- [ ] `test_field_with_fresh_update_does_not_become_at_risk`

**`test_services.py` — StageTransitionService**
- [ ] `test_valid_transition_planted_to_growing`
- [ ] `test_valid_transition_growing_to_ready`
- [ ] `test_valid_transition_ready_to_harvested`
- [ ] `test_invalid_transition_planted_to_harvested_raises_error`
- [ ] `test_invalid_transition_growing_to_planted_raises_error`
- [ ] `test_harvested_to_any_stage_raises_error`
- [ ] `test_apply_update_creates_field_update_record`
- [ ] `test_apply_update_advances_field_stage`
- [ ] `test_apply_update_is_atomic_on_failure`

**`test_views.py`**
- [ ] `test_admin_can_list_all_fields`
- [ ] `test_agent_can_only_list_assigned_fields`
- [ ] `test_agent_cannot_see_unassigned_fields`
- [ ] `test_unauthenticated_request_returns_401`
- [ ] `test_admin_can_create_field`
- [ ] `test_agent_cannot_create_field_returns_403`
- [ ] `test_admin_can_assign_field_to_agent`
- [ ] `test_admin_cannot_assign_field_to_admin_user`
- [ ] `test_admin_can_reassign_field_to_different_agent`
- [ ] `test_agent_can_update_stage_on_own_field`
- [ ] `test_agent_cannot_update_stage_on_unassigned_field_returns_403`
- [ ] `test_invalid_stage_transition_returns_400`
- [ ] `test_update_stage_creates_field_update_record`
- [ ] `test_field_response_includes_computed_status`
- [ ] `test_field_response_includes_latest_update`
- [ ] `test_admin_can_delete_field`
- [ ] `test_agent_cannot_delete_field_returns_403`
- [ ] `test_field_list_is_paginated`

---

### 11.4 `updates` Tests

**`test_models.py`**
- [ ] `test_update_creates_with_required_fields`
- [ ] `test_updates_are_ordered_by_created_at_desc`

**`test_views.py`**
- [ ] `test_admin_can_list_all_updates`
- [ ] `test_agent_can_only_see_own_updates`
- [ ] `test_agent_cannot_see_other_agents_updates`
- [ ] `test_updates_filterable_by_field_id`
- [ ] `test_agent_can_filter_updates_only_for_own_field`
- [ ] `test_no_post_endpoint_on_updates_returns_405`

---

### 11.5 `dashboard` Tests

**`test_views.py`**
- [ ] `test_admin_dashboard_returns_total_fields_count`
- [ ] `test_admin_dashboard_returns_status_breakdown`
- [ ] `test_admin_dashboard_returns_stage_breakdown`
- [ ] `test_admin_dashboard_returns_unassigned_fields_count`
- [ ] `test_admin_dashboard_returns_recent_updates`
- [ ] `test_agent_dashboard_returns_only_assigned_field_count`
- [ ] `test_agent_dashboard_status_breakdown_matches_assigned_fields`
- [ ] `test_admin_agents_endpoint_returns_per_agent_breakdown`
- [ ] `test_agent_cannot_access_admin_agents_endpoint_returns_403`
- [ ] `test_unauthenticated_dashboard_returns_401`
- [ ] `test_dashboard_role_field_matches_requesting_user_role`

---

## Appendix: Demo Credentials (seed data)

The `accounts` app should provide a management command `python manage.py seed_demo` that creates:

| Role | Email | Password |
|---|---|---|
| Admin | `admin@smartseason.com` | `Admin@1234` |
| Agent | `agent1@smartseason.com` | `Agent@1234` |
| Agent | `agent2@smartseason.com` | `Agent@1234` |

The seed command should also create 6–8 demo fields in various stages, assigned across the two agents, so the dashboard has meaningful data on first run.
