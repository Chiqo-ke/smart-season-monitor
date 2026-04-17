# Smart Season Monitor — Backend API

A Django REST Framework backend for monitoring agricultural fields across growing seasons. It tracks field stage progression (planted → growing → ready → harvested), computes field health status, manages agent assignments, and provides a dashboard with aggregated metrics.

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Architecture](#2-architecture)
3. [Setup & Installation](#3-setup--installation)
4. [Environment Variables](#4-environment-variables)
5. [Running the Server](#5-running-the-server)
6. [Database Seeding](#6-database-seeding)
7. [Running Tests](#7-running-tests)
8. [API Reference](#8-api-reference)
9. [Role & Permission System](#9-role--permission-system)
10. [Domain Rules](#10-domain-rules)
11. [Demo Credentials](#11-demo-credentials)

---

## 1. System Overview

**Smart Season Monitor** gives agricultural teams real-time visibility into the health and progression of crop fields throughout a growing season. Administrators manage fields and agents; agents log stage transitions for their assigned fields; the system automatically computes each field's health status based on days since planting and current stage.

---

## 2. Architecture

```
smart-season-monitor/
└── backend/
    └── smartseason/          ← Django project root
        ├── config/
        │   ├── settings/
        │   │   ├── base.py           # Shared settings
        │   │   ├── development.py    # Dev overrides (DEBUG=True)
        │   │   └── production.py     # Prod overrides
        │   └── urls.py              # Root URL configuration
        ├── apps/
        │   ├── accounts/     ← Users, JWT auth, role system
        │   ├── fields/       ← Field model, status/stage services
        │   ├── updates/      ← Immutable FieldUpdate log
        │   └── dashboard/    ← Read-only aggregation views
        ├── conftest.py       ← Shared pytest fixtures
        ├── manage.py
        ├── requirements.txt
        └── .env.example
```

**Key packages:**

| Package | Version | Purpose |
|---|---|---|
| Django | ≥ 6.0 | Web framework |
| djangorestframework | ≥ 3.17 | REST API toolkit |
| djangorestframework-simplejwt | ≥ 5.5 | JWT authentication |
| django-cors-headers | ≥ 4.9 | CORS middleware |
| psycopg2-binary | ≥ 2.9 | PostgreSQL adapter |
| python-decouple | ≥ 3.8 | `.env` config loading |
| pytest / pytest-django | ≥ 9.0 / 4.12 | Test runner |
| factory-boy | ≥ 3.3 | Test data factories |

---

## 3. Setup & Installation

### Prerequisites

- Python 3.11+
- PostgreSQL 14+
- Git

### Steps

```bash
# 1. Clone the repository
git clone <repo-url>
cd smart-season-monitor/backend/smartseason

# 2. Create and activate virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment (see section 4)
cp .env.example .env
# Edit .env with your values

# 5. Create PostgreSQL database
psql -U postgres -c "CREATE DATABASE smartseason;"

# 6. Apply migrations
python manage.py migrate --settings=config.settings.development

# 7. (Optional) Seed demo data
python manage.py seed_demo --settings=config.settings.development
```

---

## 4. Environment Variables

Copy `.env.example` to `.env` and fill in the values:

```env
SECRET_KEY=your-secret-key-here        # Django secret key (keep it secret)
DEBUG=True                              # Set False in production
ALLOWED_HOSTS=localhost,127.0.0.1      # Comma-separated allowed hosts

DB_NAME=smartseason                    # PostgreSQL database name
DB_USER=postgres                       # PostgreSQL user
DB_PASSWORD=yourpassword               # PostgreSQL password
DB_HOST=localhost                      # PostgreSQL host
DB_PORT=5432                           # PostgreSQL port

CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8081
```

All values are loaded via `python-decouple`; never hard-code secrets.

---

## 5. Running the Server

```bash
# Development
python manage.py runserver --settings=config.settings.development

# The API is available at http://localhost:8000/api/v1/
```

---

## 6. Database Seeding

The `seed_demo` management command creates a ready-to-use dataset:

```bash
python manage.py seed_demo --settings=config.settings.development
```

This creates:
- **3 users**: 1 admin + 2 agents (see [Demo Credentials](#11-demo-credentials))
- **8 fields**: various crop types, stages, and assignments
- **6 field updates**: stage transition log entries

---

## 7. Running Tests

Tests are located under each app's `tests/` directory. Run all 46 tests from the project root:

```bash
cd backend/smartseason
python -m pytest --ds=config.settings.development -v
```

Expected output: **46 passed**

The test suite uses:
- `pytest-django` for database isolation (each test runs in a transaction that is rolled back)
- `factory-boy` factories for test data (no dependency on seeded data)
- A separate `test_smartseason` PostgreSQL database (created automatically by pytest)

---

## 8. API Reference

**Base URL:** `http://localhost:8000/api/v1/`

All protected endpoints require a JWT Bearer token in the `Authorization` header:

```
Authorization: Bearer <access_token>
```

Paginated list responses follow the format:

```json
{
  "count": 8,
  "next": null,
  "previous": null,
  "results": [...]
}
```

---

### Authentication

#### `POST /api/v1/auth/login/`

Authenticate and receive JWT tokens.

**Auth required:** No

**Request body:**
```json
{
  "email": "admin@smartseason.com",
  "password": "Admin@1234"
}
```

**Response `200 OK`:**
```json
{
  "access": "<jwt-access-token>",
  "refresh": "<jwt-refresh-token>",
  "user": {
    "id": 1,
    "email": "admin@smartseason.com",
    "username": "admin",
    "role": "admin",
    "first_name": "Admin",
    "last_name": "User",
    "is_active": true
  }
}
```

Access tokens expire after **60 minutes**. Refresh tokens expire after **7 days**.

---

#### `POST /api/v1/auth/token/refresh/`

Exchange a refresh token for a new access token.

**Auth required:** No

**Request body:**
```json
{
  "refresh": "<jwt-refresh-token>"
}
```

**Response `200 OK`:**
```json
{
  "access": "<new-jwt-access-token>"
}
```

---

#### `POST /api/v1/auth/logout/`

Blacklist the refresh token to invalidate the session.

**Auth required:** Yes (Bearer token)

**Request body:**
```json
{
  "refresh": "<jwt-refresh-token>"
}
```

**Response `204 No Content`**

---

### Users

#### `GET /api/v1/users/`

List all users. **Admin only.**

**Auth required:** Yes — admin role

**Response `200 OK`:** Paginated list of user objects.

```json
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "email": "admin@smartseason.com",
      "username": "admin",
      "role": "admin",
      "first_name": "Admin",
      "last_name": "User",
      "is_active": true
    }
  ]
}
```

---

#### `GET /api/v1/users/me/`

Return the currently authenticated user's profile.

**Auth required:** Yes

**Response `200 OK`:**
```json
{
  "id": 1,
  "email": "admin@smartseason.com",
  "username": "admin",
  "role": "admin",
  "first_name": "Admin",
  "last_name": "User",
  "is_active": true
}
```

---

### Fields

#### `GET /api/v1/fields/`

List fields. Admins see all fields; agents see only their assigned fields.

**Auth required:** Yes

**Response `200 OK`:** Paginated list of field objects.

```json
{
  "count": 8,
  "results": [
    {
      "id": 1,
      "name": "North Maize Plot",
      "crop_type": "Maize",
      "planting_date": "2026-02-17",
      "stage": "growing",
      "status": "active",
      "assigned_to": { "id": 2, "email": "agent1@smartseason.com", ... },
      "created_by": { "id": 1, "email": "admin@smartseason.com", ... },
      "created_at": "2026-04-17T21:10:24.276733Z",
      "updated_at": "2026-04-17T21:10:24.276754Z"
    }
  ]
}
```

**`status` values:** `active` | `at_risk` | `completed`  
> `status` is a computed property (not a database column); see [Domain Rules](#10-domain-rules).

---

#### `POST /api/v1/fields/`

Create a new field. **Admin only.**

**Auth required:** Yes — admin role

**Request body:**
```json
{
  "name": "East Sorghum Block",
  "crop_type": "Sorghum",
  "planting_date": "2026-04-01"
}
```

**Response `201 Created`:** Full field object. Initial `stage` is `planted`.

---

#### `GET /api/v1/fields/{id}/`

Retrieve a single field.

**Auth required:** Yes (admin sees any; agent sees only assigned fields)

**Response `200 OK`:** Full field object.

---

#### `PATCH /api/v1/fields/{id}/`

Partially update a field's metadata (name, crop_type, planting_date). **Admin only.**

**Auth required:** Yes — admin role

**Request body (any subset):**
```json
{
  "name": "East Sorghum Block (Updated)"
}
```

**Response `200 OK`:** Updated field object.

---

#### `DELETE /api/v1/fields/{id}/`

Delete a field and all associated updates. **Admin only.**

**Auth required:** Yes — admin role

**Response `204 No Content`**

---

#### `POST /api/v1/fields/{id}/assign/`

Assign a field to an agent. **Admin only.**

**Auth required:** Yes — admin role

**Request body:**
```json
{
  "agent_id": 2
}
```

**Response `200 OK`:** Updated field object with `assigned_to` populated.

---

#### `POST /api/v1/fields/{id}/update-stage/`

Advance a field's stage to the next stage in the linear progression. Agents may only update their own assigned fields; admins may update any field.

**Auth required:** Yes

**Stage progression (strict linear order):**
```
planted → growing → ready → harvested
```

Skipping a stage or reversing raises a `400 Bad Request`.

**Request body:**
```json
{
  "stage": "growing",
  "notes": "Germination complete, uniform stand established"
}
```

**Response `201 Created`:** The newly created `FieldUpdate` object.

```json
{
  "id": 7,
  "field": { ... },
  "agent": { "id": 2, "email": "agent1@smartseason.com", ... },
  "stage": "growing",
  "notes": "Germination complete, uniform stand established",
  "created_at": "2026-04-20T09:00:00.000000Z"
}
```

---

### Updates

#### `GET /api/v1/updates/`

List all field update log entries. Read-only. Admins see all updates; agents see only updates for their assigned fields.

**Auth required:** Yes

**Response `200 OK`:** Paginated list of update objects (see `FieldUpdate` shape above).

> Updates are **immutable** and **append-only**. They can only be created via `POST /fields/{id}/update-stage/`.

---

### Dashboard

#### `GET /api/v1/dashboard/`

Return aggregated statistics for the current user.

**Auth required:** Yes

**Response `200 OK`:**
```json
{
  "role": "admin",
  "summary": {
    "total_fields": 8,
    "total_agents": 2,
    "status_breakdown": {
      "active": 6,
      "at_risk": 2,
      "completed": 0
    },
    "stage_breakdown": {
      "planted": 3,
      "growing": 3,
      "ready": 2,
      "harvested": 0
    },
    "unassigned_fields": 1,
    "fields_updated_today": 0
  },
  "recent_updates": [ ... ]
}
```

---

#### `GET /api/v1/dashboard/agents/`

List all agents with basic profile info. **Admin only.**

**Auth required:** Yes — admin role

**Response `200 OK`:**
```json
[
  {
    "id": 2,
    "email": "agent1@smartseason.com",
    "username": "agent1",
    "role": "agent",
    "first_name": "Alice",
    "last_name": "Agent",
    "is_active": true
  },
  {
    "id": 3,
    "email": "agent2@smartseason.com",
    "username": "agent2",
    "role": "agent",
    "first_name": "Bob",
    "last_name": "Agent",
    "is_active": true
  }
]
```

---

## 9. Role & Permission System

Two roles are supported:

| Role | Description |
|---|---|
| `admin` | Full access to all resources. Can create/edit/delete fields, assign agents, and view all data. |
| `agent` | Restricted to their own assigned fields. Can view and advance the stage of assigned fields only. |

### Permission Classes

| Class | Usage |
|---|---|
| `IsAdminRole` | Requires `role == "admin"` |
| `IsAgentRole` | Requires `role == "agent"` |
| `IsAdminOrReadOwn` | Admin has full access; agent has read/write access to own resources |

Authentication uses **JWT Bearer tokens** issued at login (`POST /auth/login/`). The `Authorization: Bearer <token>` header must be present on all protected endpoints.

---

## 10. Domain Rules

### `Field.status` is a Computed Property

`Field.status` is **not stored in the database**. It is a Python `@property` that delegates to `FieldStatusService.compute_status(field)` at read time. The status is derived from:

- The field's `planting_date`
- The field's current `stage`
- Elapsed days since planting

| Status | Meaning |
|---|---|
| `active` | Field is progressing normally |
| `at_risk` | Field is overdue for a stage transition |
| `completed` | Field has reached `harvested` |

### Stage Transitions Are Strictly Linear

The four stages must be traversed **in order**, one at a time:

```
planted → growing → ready → harvested
```

- Skipping stages raises a `ValidationError` (400).
- Reversing (e.g., `ready → planted`) raises a `ValidationError` (400).
- Every transition is performed atomically by `StageTransitionService.apply_update()`.

### Updates Are Immutable and Append-Only

`FieldUpdate` records are written once at the time of a stage transition and **never modified or deleted**. They form an audit log.

The only way to create a `FieldUpdate` is via `POST /api/v1/fields/{id}/update-stage/`. The `/api/v1/updates/` endpoint is **read-only**.

---

## 11. Demo Credentials

Available after running `python manage.py seed_demo`:

| Role | Email | Password |
|---|---|---|
| Admin | `admin@smartseason.com` | `Admin@1234` |
| Agent | `agent1@smartseason.com` | `Agent@1234` |
| Agent | `agent2@smartseason.com` | `Agent@1234` |

> These credentials are for local development only. Never use them in production.
