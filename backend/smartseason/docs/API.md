# API Reference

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

## Table of Contents

1. [Authentication](#authentication)
2. [Users](#users)
3. [Fields](#fields)
4. [Updates](#updates)
5. [Dashboard](#dashboard)
6. [Error Handling](#error-handling)

---

## Authentication

### `POST /api/v1/auth/login/`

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

**Notes:**
- Access tokens expire after **60 minutes**
- Refresh tokens expire after **7 days**
- Use `email` (not username) for login
- Demo credentials available after seeding (see [SETUP.md](./SETUP.md))

---

### `POST /api/v1/auth/token/refresh/`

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

### `POST /api/v1/auth/logout/`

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

## Users

### `GET /api/v1/users/`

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

**Error responses:**
- `403 Forbidden` — Insufficient permissions (not admin)

---

### `GET /api/v1/users/me/`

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

## Fields

### `GET /api/v1/fields/`

List fields. Admins see all fields; agents see only their assigned fields.

**Auth required:** Yes

**Query parameters:**
- `page` (optional): Page number for pagination (default: 1)
- `page_size` (optional): Results per page (default: 10)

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
      "assigned_to": {
        "id": 2,
        "email": "agent1@smartseason.com",
        "username": "agent1",
        "role": "agent",
        "first_name": "Alice",
        "last_name": "Agent"
      },
      "created_by": {
        "id": 1,
        "email": "admin@smartseason.com",
        "username": "admin",
        "role": "admin",
        "first_name": "Admin",
        "last_name": "User"
      },
      "created_at": "2026-04-17T21:10:24.276733Z",
      "updated_at": "2026-04-17T21:10:24.276754Z"
    }
  ]
}
```

**Status values:**
- `active` — Field is progressing normally
- `at_risk` — Field is overdue for a stage transition
- `completed` — Field has reached harvested stage

**Stage values:**
- `planted` — Initial stage after field creation
- `growing` — Vegetation and growth phase
- `ready` — Ready for harvest
- `harvested` — Final stage, season complete

---

### `POST /api/v1/fields/`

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

```json
{
  "id": 9,
  "name": "East Sorghum Block",
  "crop_type": "Sorghum",
  "planting_date": "2026-04-01",
  "stage": "planted",
  "status": "active",
  "assigned_to": null,
  "created_by": { ... },
  "created_at": "2026-04-21T10:00:00.000000Z",
  "updated_at": "2026-04-21T10:00:00.000000Z"
}
```

**Error responses:**
- `400 Bad Request` — Invalid request body
- `403 Forbidden` — Insufficient permissions (not admin)

---

### `GET /api/v1/fields/{id}/`

Retrieve a single field.

**Auth required:** Yes (admin sees any; agent sees only assigned fields)

**Response `200 OK`:** Full field object.

**Error responses:**
- `404 Not Found` — Field does not exist
- `403 Forbidden` — Agent does not have access to this field

---

### `PATCH /api/v1/fields/{id}/`

Partially update a field's metadata (name, crop_type, planting_date). **Admin only.**

**Auth required:** Yes — admin role

**Request body (any subset):**
```json
{
  "name": "East Sorghum Block (Updated)"
}
```

**Response `200 OK`:** Updated field object.

**Error responses:**
- `400 Bad Request` — Invalid request body
- `403 Forbidden` — Insufficient permissions (not admin)
- `404 Not Found` — Field does not exist

---

### `DELETE /api/v1/fields/{id}/`

Delete a field and all associated updates. **Admin only.**

**Auth required:** Yes — admin role

**Response `204 No Content`**

**Error responses:**
- `403 Forbidden` — Insufficient permissions (not admin)
- `404 Not Found` — Field does not exist

---

### `POST /api/v1/fields/{id}/assign/`

Assign a field to an agent. **Admin only.**

**Auth required:** Yes — admin role

**Request body:**
```json
{
  "agent_id": 2
}
```

**Response `200 OK`:** Updated field object with `assigned_to` populated.

```json
{
  "id": 1,
  "name": "North Maize Plot",
  "crop_type": "Maize",
  "planting_date": "2026-02-17",
  "stage": "growing",
  "status": "active",
  "assigned_to": {
    "id": 2,
    "email": "agent1@smartseason.com",
    ...
  },
  ...
}
```

**Error responses:**
- `400 Bad Request` — Invalid agent_id or agent does not exist
- `403 Forbidden` — Insufficient permissions (not admin)
- `404 Not Found` — Field does not exist

---

### `POST /api/v1/fields/{id}/update-stage/`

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
  "field": {
    "id": 1,
    "name": "North Maize Plot",
    ...
  },
  "agent": {
    "id": 2,
    "email": "agent1@smartseason.com",
    ...
  },
  "stage": "growing",
  "notes": "Germination complete, uniform stand established",
  "created_at": "2026-04-20T09:00:00.000000Z"
}
```

**Error responses:**
- `400 Bad Request` — Invalid stage or non-linear transition
- `403 Forbidden` — Agent does not have permission to update this field
- `404 Not Found` — Field does not exist

---

## Updates

### `GET /api/v1/updates/`

List all field update log entries. Read-only. Admins see all updates; agents see only updates for their assigned fields.

**Auth required:** Yes

**Query parameters:**
- `page` (optional): Page number for pagination (default: 1)
- `page_size` (optional): Results per page (default: 10)

**Response `200 OK`:** Paginated list of update objects.

```json
{
  "count": 6,
  "results": [
    {
      "id": 1,
      "field": { ... },
      "agent": { ... },
      "stage": "planted",
      "notes": "Field prepared and seeds sown",
      "created_at": "2026-04-17T21:10:24.276733Z"
    }
  ]
}
```

**Important:**
- Updates are **immutable** and **append-only**. They can only be created via `POST /fields/{id}/update-stage/`.
- No update deletion or modification is possible.
- Updates form a permanent audit trail of all stage transitions.

---

## Dashboard

### `GET /api/v1/dashboard/`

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
  "recent_updates": [
    {
      "id": 6,
      "field": { "id": 1, "name": "North Maize Plot", ... },
      "agent": { "id": 2, "email": "agent1@smartseason.com", ... },
      "stage": "growing",
      "notes": "Germination complete",
      "created_at": "2026-04-20T09:00:00.000000Z"
    }
  ]
}
```

**Notes:**
- Admins see statistics for **all fields**
- Agents see statistics for **only their assigned fields**

---

### `GET /api/v1/dashboard/agents/`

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

**Error responses:**
- `403 Forbidden` — Insufficient permissions (not admin)

---

## Error Handling

All error responses include a JSON body with `detail` and optional additional fields:

```json
{
  "detail": "Invalid credentials"
}
```

Common HTTP status codes:

| Code | Meaning |
|---|---|
| `200` | OK — Successful GET/PATCH |
| `201` | Created — Successful POST (creates resource) |
| `204` | No Content — Successful DELETE/logout |
| `400` | Bad Request — Invalid input (validation error) |
| `401` | Unauthorized — Missing or invalid JWT token |
| `403` | Forbidden — Insufficient permissions |
| `404` | Not Found — Resource does not exist |
| `500` | Internal Server Error — Server error (see logs) |

---

## Authentication & Authorization

### JWT Token Flow

1. User calls `POST /auth/login/` with email and password
2. Server returns `access` (60 min) and `refresh` (7 days) tokens
3. Client includes `Authorization: Bearer <access>` on protected endpoints
4. When access expires, client calls `POST /auth/token/refresh/` with refresh token
5. Server returns new access token
6. On logout, client calls `POST /auth/logout/` to blacklist refresh token

### Role-Based Access Control (RBAC)

| Resource | Admin | Agent |
|---|---|---|
| `GET /users/` | ✅ All users | ❌ Forbidden |
| `GET /users/me/` | ✅ Own profile | ✅ Own profile |
| `GET /fields/` | ✅ All fields | ✅ Own assigned fields |
| `POST /fields/` | ✅ Create | ❌ Forbidden |
| `PATCH /fields/{id}/` | ✅ Update any | ❌ Forbidden |
| `DELETE /fields/{id}/` | ✅ Delete any | ❌ Forbidden |
| `POST /fields/{id}/assign/` | ✅ Assign any | ❌ Forbidden |
| `POST /fields/{id}/update-stage/` | ✅ Update any | ✅ Own assigned fields only |
| `GET /updates/` | ✅ All updates | ✅ Own field updates |
| `GET /dashboard/` | ✅ All data | ✅ Own field data |
| `GET /dashboard/agents/` | ✅ All agents | ❌ Forbidden |
