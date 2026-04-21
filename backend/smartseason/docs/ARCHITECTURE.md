# System Architecture

This document provides a detailed overview of the Smart Season Monitor backend architecture, including system design, components, and key patterns.

---

## Table of Contents

1. [Overview](#overview)
2. [Project Structure](#project-structure)
3. [Technology Stack](#technology-stack)
4. [Domain Models](#domain-models)
5. [Service Layer](#service-layer)
6. [API Design](#api-design)
7. [Authentication & Authorization](#authentication--authorization)
8. [Database Design](#database-design)
9. [Data Flow](#data-flow)

---

## Overview

**Smart Season Monitor** is a Django REST Framework API for agricultural field monitoring. The system provides:

- **Field lifecycle management** — track fields through growing seasons (planted → growing → ready → harvested)
- **Automated status computation** — compute health status based on elapsed time and stage
- **Agent assignment** — assign fields to agents for monitoring and updates
- **Immutable audit trail** — append-only update log for traceability
- **Dashboard analytics** — aggregated statistics and summaries

---

## Project Structure

```
backend/smartseason/          ← Django project root
│
├── config/                   ← Django configuration
│   ├── settings/
│   │   ├── base.py          # Shared settings (DB, middleware, apps, etc.)
│   │   ├── development.py   # Dev overrides (DEBUG=True, test DB, etc.)
│   │   └── production.py    # Prod overrides (security, allowed hosts, etc.)
│   ├── urls.py              # Root URL router
│   └── wsgi.py              # WSGI application entry point
│
├── apps/
│   ├── accounts/            ← User management, authentication
│   │   ├── models.py        # User model (custom AUTH_USER_MODEL)
│   │   ├── serializers.py   # UserSerializer, LoginSerializer
│   │   ├── views.py         # LoginView, RefreshTokenView, LogoutView, UserViewSet
│   │   ├── permissions.py   # IsAdminRole, IsAgentRole, IsAdminOrReadOwn
│   │   ├── urls.py          # auth/, users/ routes
│   │   ├── urls_users.py    # /users/ routes
│   │   └── tests/
│   │       └── test_auth.py # Auth endpoint tests
│   │
│   ├── fields/              ← Core domain: Field management
│   │   ├── models.py        # Field model (status is @property)
│   │   ├── serializers.py   # FieldSerializer, FieldUpdateSerializer
│   │   ├── views.py         # FieldViewSet with custom update-stage action
│   │   ├── services.py      # FieldStatusService, StageTransitionService
│   │   ├── permissions.py   # IsFieldOwnerOrAdmin
│   │   ├── urls.py          # /fields/ routes
│   │   └── tests/
│   │       └── test_fields.py # Field CRUD and stage update tests
│   │
│   ├── updates/             ← Read-only update log (audit trail)
│   │   ├── models.py        # FieldUpdate model (immutable)
│   │   ├── serializers.py   # FieldUpdateSerializer
│   │   ├── views.py         # FieldUpdateViewSet (read-only)
│   │   ├── urls.py          # /updates/ routes
│   │   └── tests/
│   │       └── test_updates.py
│   │
│   └── dashboard/           ← Aggregation and analytics
│       ├── views.py         # DashboardView, AgentsListView
│       ├── serializers.py   # DashboardSerializer
│       ├── urls.py          # /dashboard/ routes
│       └── tests/
│           └── test_dashboard.py
│
├── conftest.py              ← Shared pytest fixtures
├── manage.py                # Django management CLI
├── requirements.txt         # Python dependencies
├── .env.example             # Environment template
└── README.md                # Quick start guide
```

---

## Technology Stack

| Layer | Technology | Version |
|---|---|---|
| **Language** | Python | 3.11+ |
| **Framework** | Django | 6.0+ |
| **API** | Django REST Framework (DRF) | 3.17+ |
| **Database** | PostgreSQL | 14+ |
| **Authentication** | djangorestframework-simplejwt | 5.5+ |
| **CORS** | django-cors-headers | 4.9+ |
| **Config** | python-decouple | 3.8+ |
| **Testing** | pytest, pytest-django, factory-boy | 9.0+ / 4.12+ / 3.3+ |
| **DB Driver** | psycopg2-binary | 2.9+ |

---

## Domain Models

### User Model (`accounts.User`)

Custom user model with role-based access control.

```python
class User(AbstractUser):
    ROLE_CHOICES = [
        ("admin", "Administrator"),
        ("agent", "Field Agent"),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="agent")
```

**Roles:**
- **admin** — Full access to all resources
- **agent** — Limited to own assigned fields

### Field Model (`fields.Field`)

Represents an agricultural field being monitored.

```python
class Field(models.Model):
    STAGE_CHOICES = [
        ("planted", "Planted"),
        ("growing", "Growing"),
        ("ready", "Ready for Harvest"),
        ("harvested", "Harvested"),
    ]
    
    name = models.CharField(max_length=255)
    crop_type = models.CharField(max_length=100)
    planting_date = models.DateField()
    stage = models.CharField(max_length=20, choices=STAGE_CHOICES, default="planted")
    assigned_to = models.ForeignKey(User, null=True, blank=True, ...)
    created_by = models.ForeignKey(User, ...)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    @property
    def status(self):
        # Computed at read time by FieldStatusService
        return FieldStatusService.compute_status(self)
```

**Key design decisions:**

1. **`status` is not a database column** — It's a `@property` computed at read time based on elapsed days and current stage. This eliminates stale data and ensures consistency.
2. **Stage transitions are linear** — The `STAGE_CHOICES` tuple defines the strict order; `StageTransitionService` enforces it.
3. **`assigned_to` tracks agent ownership** — Agents can only view/modify fields assigned to them.

### FieldUpdate Model (`updates.FieldUpdate`)

Immutable log of stage transitions (audit trail).

```python
class FieldUpdate(models.Model):
    field = models.ForeignKey(Field, on_delete=models.CASCADE, related_name="updates")
    agent = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, ...)
    stage = models.CharField(max_length=20, choices=Field.STAGE_CHOICES)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ["-created_at"]  # Newest first
```

**Key design decisions:**

1. **Immutable and append-only** — No update or delete is allowed. Updates are created exclusively by `StageTransitionService`.
2. **Foreign key to `agent`** — Records who made the transition.
3. **Auto-created timestamp** — Tracks when each transition occurred.

---

## Service Layer

The service layer encapsulates business logic, keeping views and models thin.

### FieldStatusService

Computes the health status of a field based on:
- Elapsed days since planting
- Current stage

```python
class FieldStatusService:
    @staticmethod
    def compute_status(field: Field) -> str:
        """
        Returns: "active" | "at_risk" | "completed"
        """
        if field.stage == "harvested":
            return "completed"
        
        days_elapsed = (datetime.now().date() - field.planting_date).days
        
        # Timeline expectations (configurable)
        stage_timeline = {
            "planted": 10,    # Should reach "growing" within 10 days
            "growing": 60,    # Should reach "ready" within 60 days
            "ready": 30,      # Should reach "harvested" within 30 days
        }
        
        expected_days = stage_timeline.get(field.stage, 0)
        if days_elapsed > expected_days:
            return "at_risk"
        
        return "active"
```

### StageTransitionService

Handles all stage transitions atomically, enforcing business rules.

```python
class StageTransitionService:
    STAGE_ORDER = ["planted", "growing", "ready", "harvested"]
    
    @staticmethod
    def apply_update(field: Field, new_stage: str, agent: User, notes: str) -> FieldUpdate:
        """
        Atomically transition field to next stage and create audit log entry.
        Raises ValidationError if:
          - new_stage is not the next stage in order
          - new_stage is the same or previous stage
        """
        current_idx = StageTransitionService.STAGE_ORDER.index(field.stage)
        new_idx = StageTransitionService.STAGE_ORDER.index(new_stage)
        
        if new_idx != current_idx + 1:
            raise ValidationError(
                f"Cannot transition from {field.stage} to {new_stage}. "
                f"Expected {StageTransitionService.STAGE_ORDER[current_idx + 1]}"
            )
        
        # Atomic transaction
        with transaction.atomic():
            field.stage = new_stage
            field.save()
            
            update = FieldUpdate.objects.create(
                field=field,
                agent=agent,
                stage=new_stage,
                notes=notes
            )
            
        return update
```

---

## API Design

### RESTful Conventions

All endpoints follow REST conventions:

| Method | Endpoint | Action | Return |
|---|---|---|---|
| `GET` | `/fields/` | List | 200 OK (paginated) |
| `POST` | `/fields/` | Create | 201 Created |
| `GET` | `/fields/{id}/` | Retrieve | 200 OK |
| `PATCH` | `/fields/{id}/` | Partial update | 200 OK |
| `DELETE` | `/fields/{id}/` | Delete | 204 No Content |
| `POST` | `/fields/{id}/update-stage/` | Custom action | 201 Created |

### Custom Actions

The `FieldViewSet` includes custom actions:

```python
class FieldViewSet(viewsets.ModelViewSet):
    ...
    
    @action(detail=True, methods=["post"])
    def update_stage(self, request, pk=None):
        """POST /fields/{id}/update-stage/"""
        field = self.get_object()
        serializer = FieldUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        new_stage = serializer.validated_data["stage"]
        notes = serializer.validated_data.get("notes", "")
        
        update = StageTransitionService.apply_update(
            field=field,
            new_stage=new_stage,
            agent=request.user,
            notes=notes
        )
        
        return Response(FieldUpdateSerializer(update).data, status=201)
    
    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        """POST /fields/{id}/assign/"""
        field = self.get_object()
        agent_id = request.data.get("agent_id")
        
        agent = User.objects.get(id=agent_id)
        field.assigned_to = agent
        field.save()
        
        return Response(FieldSerializer(field).data)
```

---

## Authentication & Authorization

### JWT Token Flow

```
Client                          Server
  │
  ├─ POST /auth/login/ ────────────>
  │  (email, password)
  │                    <────────────┤ 200 OK
  │                     (access, refresh, user)
  │
  ├─ GET /fields/ ───────────────────>
  │  Authorization: Bearer <access>
  │                    <────────────┤ 200 OK (paginated fields)
  │
  │ [after 60 minutes]
  │
  ├─ POST /auth/token/refresh/ ──────>
  │  (refresh)
  │                    <────────────┤ 200 OK
  │                       (new access)
  │
  ├─ POST /auth/logout/ ────────────>
  │  Authorization: Bearer <access>
  │  (refresh)
  │                    <────────────┤ 204 No Content
```

### Role-Based Access Control (RBAC)

Custom permission classes enforce role-based rules:

```python
class IsAdminRole(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.role == "admin"

class IsAgentRole(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.role == "agent"

class IsAdminOrReadOwn(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.user.role == "admin":
            return True
        # Agents can read/write their own fields
        return request.method in ["GET", "POST"]
    
    def has_object_permission(self, request, view, obj):
        if request.user.role == "admin":
            return True
        # Agent can only access their own assigned fields
        return obj.assigned_to_id == request.user.id
```

---

## Database Design

### Tables

```
┌─────────────────┐
│ accounts_user   │
├─────────────────┤
│ id (PK)         │
│ email           │
│ username        │
│ role (admin/agent)
│ password_hash   │
│ first_name      │
│ last_name       │
│ is_active       │
│ created_at      │
└─────────────────┘
        │
        │ (created_by)
        ├──────────────────────┐
        │                      │
        v                      v
┌────────────────────┐  ┌──────────────────┐
│  fields_field      │  │ updates_fieldupdate
├────────────────────┤  ├──────────────────┤
│ id (PK)            │  │ id (PK)          │
│ name               │  │ field_id (FK)    │
│ crop_type          │  │ agent_id (FK)    │
│ planting_date      │  │ stage            │
│ stage              │  │ notes            │
│ assigned_to_id (FK)│<─│ created_at       │
│ created_by_id (FK) │  └──────────────────┘
│ created_at         │
│ updated_at         │
└────────────────────┘
```

### Key Relationships

- **User → Field** (one-to-many via `created_by`) — Admin creates fields
- **User → Field** (one-to-many via `assigned_to`) — Agent assigned to field
- **Field → FieldUpdate** (one-to-many) — Each field has update history
- **User → FieldUpdate** (one-to-many via `agent`) — Agent records update

---

## Data Flow

### 1. Field Creation Flow

```
Admin calls POST /fields/
│
├─ DRF validates request body
├─ FieldViewSet.create() called
├─ FieldSerializer saves new Field
│  └─ created_by = request.user (admin)
│  └─ stage = "planted" (default)
│  └─ assigned_to = None
│
└─ Response: 201 Created + full Field object
```

### 2. Stage Transition Flow

```
Agent calls POST /fields/{id}/update-stage/
│
├─ DRF validates request body
├─ FieldViewSet.update_stage() called
├─ FieldUpdateSerializer validates stage
│
├─ StageTransitionService.apply_update()
│  ├─ Verify next stage in order
│  ├─ Atomically update field.stage
│  └─ Create FieldUpdate audit entry
│
└─ Response: 201 Created + FieldUpdate object
```

### 3. Field Status Computation Flow

```
GET /fields/ or GET /fields/{id}/
│
├─ DRF queries Field(s) from database
├─ FieldSerializer.to_representation()
│  ├─ Includes field.name, field.stage, etc.
│  └─ Includes field.status (@property)
│
├─ Field.status property calls:
│  └─ FieldStatusService.compute_status(self)
│     ├─ Check if stage == "harvested" → "completed"
│     ├─ Calculate days since planting
│     ├─ Check expected timeline for stage
│     └─ Return "active" or "at_risk"
│
└─ Response: 200 OK + Fields with computed status
```

### 4. Authorization Check Flow

```
Agent calls GET /fields/{id}/
│
├─ DRF authenticates JWT token
├─ View permission check: IsAdminOrReadOwn
│  ├─ If agent.role == "admin" → allowed
│  └─ If agent.role == "agent":
│     └─ Check object_permission:
│        └─ field.assigned_to_id == agent.id?
│           ├─ Yes → allowed (200 OK)
│           └─ No → forbidden (403)
│
└─ Response: 200 OK or 403 Forbidden
```

---

## Key Design Patterns

### 1. Service Layer Separation

Business logic is isolated in service classes (`FieldStatusService`, `StageTransitionService`), not in models or views. This enables:
- Easy testing (mock services)
- Reusability across multiple views
- Clear single responsibility

### 2. Computed Properties vs. Database Columns

`Field.status` is a `@property` (computed at read time), not a database column. This:
- Eliminates stale data
- Simplifies schema (no migrations when timeline changes)
- Reduces storage overhead

### 3. Immutable Audit Trail

`FieldUpdate` is append-only (no deletes/updates). This:
- Ensures data integrity
- Provides traceability
- Supports compliance requirements

### 4. Atomic Transactions

Stage transitions use `transaction.atomic()` to ensure both field update and log entry succeed or both fail. No partial updates.

### 5. Role-Based Access Control

Custom permission classes enforce business rules:
- Admins have full access
- Agents can only view/modify their assigned fields
- Read-only endpoints (e.g., `/updates/`) enforced via `ReadOnlyModelViewSet`

---

## Deployment Considerations

See [DEPLOYMENT.md](./DEPLOYMENT.md) for production deployment guidelines, security hardening, and scaling strategies.
