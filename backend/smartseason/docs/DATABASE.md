# Database Design & Schema

Comprehensive documentation of the Smart Season Monitor database design, schema, and relationships.

---

## Table of Contents

1. [Overview](#overview)
2. [Entity-Relationship Diagram](#entity-relationship-diagram)
3. [Table Schemas](#table-schemas)
4. [Indexes](#indexes)
5. [Relationships & Constraints](#relationships--constraints)
6. [Query Examples](#query-examples)
7. [Data Integrity](#data-integrity)
8. [Performance Considerations](#performance-considerations)

---

## Overview

The database uses **PostgreSQL 14+** with a normalized, relational design. The schema supports:

- **3 core tables:** `accounts_user`, `fields_field`, `updates_fieldupdate`
- **Full audit trail:** Immutable update log with timestamps
- **RBAC:** Role-based access control via user roles
- **Constraints:** Referential integrity, NOT NULL, UNIQUE constraints
- **Indexes:** Optimized for common queries (user lookups, field listings, timestamp sorting)

---

## Entity-Relationship Diagram

```
┌──────────────────────────────────────────────────────────────┐
│                      accounts_user                           │
├──────────────────────────────────────────────────────────────┤
│ id (PK)                                                      │
│ username (UNIQUE)                                            │
│ email (UNIQUE)                                               │
│ password (hashed)                                            │
│ first_name                                                   │
│ last_name                                                    │
│ role (admin | agent)                                         │
│ is_active (boolean)                                          │
│ created_at (timestamp)                                       │
└──────────────────────────────────────────────────────────────┘
         △                           △
         │ (created_by)              │ (assigned_to)
         │                           │
         └──────────────┬────────────┘
                        │
         ┌──────────────▼──────────────┐
         │    fields_field             │
         ├─────────────────────────────┤
         │ id (PK)                     │
         │ name                        │
         │ crop_type                   │
         │ planting_date               │
         │ stage (planted|growing|...  │
         │ assigned_to_id (FK, NULL)   │
         │ created_by_id (FK)          │
         │ created_at (timestamp)      │
         │ updated_at (timestamp)      │
         └─────────────────┬───────────┘
                           │ (one-to-many)
                           │
         ┌─────────────────▼──────────────┐
         │  updates_fieldupdate           │
         ├────────────────────────────────┤
         │ id (PK)                        │
         │ field_id (FK)                  │
         │ agent_id (FK)                  │
         │ stage (planted|growing|...)    │
         │ notes (text)                   │
         │ created_at (timestamp, indexed)│
         └────────────────────────────────┘
```

---

## Table Schemas

### Table: accounts_user

User model with authentication and role-based access control.

```sql
CREATE TABLE accounts_user (
    id SERIAL PRIMARY KEY,
    username VARCHAR(150) NOT NULL UNIQUE,
    email VARCHAR(254) NOT NULL UNIQUE,
    password VARCHAR(128) NOT NULL,  -- hashed (never store plaintext)
    first_name VARCHAR(150) DEFAULT '',
    last_name VARCHAR(150) DEFAULT '',
    is_active BOOLEAN DEFAULT true,
    is_staff BOOLEAN DEFAULT false,
    is_superuser BOOLEAN DEFAULT false,
    role VARCHAR(10) NOT NULL CHECK(role IN ('admin', 'agent')),
    date_joined TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_login TIMESTAMP WITH TIME ZONE NULL
);

CREATE INDEX idx_accounts_user_email ON accounts_user(email);
CREATE INDEX idx_accounts_user_role ON accounts_user(role);
```

**Field Descriptions:**

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | SERIAL | PRIMARY KEY | Auto-incrementing user ID |
| `username` | VARCHAR(150) | UNIQUE, NOT NULL | Login username |
| `email` | VARCHAR(254) | UNIQUE, NOT NULL | Email address (used for login) |
| `password` | VARCHAR(128) | NOT NULL | Bcrypt hashed password |
| `first_name` | VARCHAR(150) | | User's first name |
| `last_name` | VARCHAR(150) | | User's last name |
| `role` | VARCHAR(10) | CHECK, NOT NULL | `admin` or `agent` |
| `is_active` | BOOLEAN | DEFAULT true | Account active flag |
| `is_staff` | BOOLEAN | DEFAULT false | Django admin access |
| `date_joined` | TIMESTAMP | DEFAULT NOW() | Account creation timestamp |
| `last_login` | TIMESTAMP | NULL | Last login timestamp |

---

### Table: fields_field

Core domain model representing agricultural fields.

```sql
CREATE TABLE fields_field (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    crop_type VARCHAR(100) NOT NULL,
    planting_date DATE NOT NULL,
    stage VARCHAR(20) NOT NULL CHECK(stage IN ('planted', 'growing', 'ready', 'harvested')),
    assigned_to_id INTEGER NULL REFERENCES accounts_user(id) ON DELETE SET NULL,
    created_by_id INTEGER NOT NULL REFERENCES accounts_user(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_fields_field_stage ON fields_field(stage);
CREATE INDEX idx_fields_field_assigned_to ON fields_field(assigned_to_id);
CREATE INDEX idx_fields_field_created_by ON fields_field(created_by_id);
CREATE INDEX idx_fields_field_created_at ON fields_field(created_at);
```

**Field Descriptions:**

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | SERIAL | PRIMARY KEY | Auto-incrementing field ID |
| `name` | VARCHAR(255) | NOT NULL | Field name (e.g., "North Maize Plot") |
| `crop_type` | VARCHAR(100) | NOT NULL | Crop being grown (e.g., "Maize") |
| `planting_date` | DATE | NOT NULL | Date field was planted |
| `stage` | VARCHAR(20) | CHECK, NOT NULL | Current growth stage (linear) |
| `assigned_to_id` | INTEGER | FOREIGN KEY, NULL | Agent assigned to field |
| `created_by_id` | INTEGER | FOREIGN KEY, NOT NULL | Admin who created field |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Record creation timestamp |
| `updated_at` | TIMESTAMP | DEFAULT NOW() | Last update timestamp |

**Notes:**
- `stage` is enforced with CHECK constraint (only valid values allowed)
- `assigned_to_id` is NULL for unassigned fields
- `created_by_id` has CASCADE delete (field deleted if creator deleted)
- `assigned_to_id` has SET NULL (field not deleted if agent deleted)

---

### Table: updates_fieldupdate

Immutable audit trail of field stage transitions.

```sql
CREATE TABLE updates_fieldupdate (
    id SERIAL PRIMARY KEY,
    field_id INTEGER NOT NULL REFERENCES fields_field(id) ON DELETE CASCADE,
    agent_id INTEGER NULL REFERENCES accounts_user(id) ON DELETE SET_NULL,
    stage VARCHAR(20) NOT NULL CHECK(stage IN ('planted', 'growing', 'ready', 'harvested')),
    notes TEXT DEFAULT '',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_updates_fieldupdate_field ON updates_fieldupdate(field_id);
CREATE INDEX idx_updates_fieldupdate_agent ON updates_fieldupdate(agent_id);
CREATE INDEX idx_updates_fieldupdate_created_at ON updates_fieldupdate(created_at DESC);
CREATE INDEX idx_updates_fieldupdate_field_created ON updates_fieldupdate(field_id, created_at DESC);
```

**Field Descriptions:**

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | SERIAL | PRIMARY KEY | Auto-incrementing update ID |
| `field_id` | INTEGER | FOREIGN KEY, NOT NULL | Reference to field |
| `agent_id` | INTEGER | FOREIGN KEY, NULL | Agent who recorded update |
| `stage` | VARCHAR(20) | CHECK, NOT NULL | Stage value at time of update |
| `notes` | TEXT | DEFAULT '' | Optional notes from agent |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Update creation timestamp |

**Notes:**
- **Immutable:** No UPDATE or DELETE operations allowed on this table (append-only log)
- `created_at` is indexed in DESC order for fast "latest updates" queries
- Composite index on `(field_id, created_at)` for field-specific history retrieval

---

## Indexes

Indexes improve query performance by avoiding full table scans.

### User Indexes

```sql
CREATE INDEX idx_accounts_user_email ON accounts_user(email);
-- Used by: Login queries, user lookups
-- Query: SELECT * FROM accounts_user WHERE email = 'admin@test.com';

CREATE INDEX idx_accounts_user_role ON accounts_user(role);
-- Used by: Agent listing, permission checks
-- Query: SELECT * FROM accounts_user WHERE role = 'agent';
```

### Field Indexes

```sql
CREATE INDEX idx_fields_field_stage ON fields_field(stage);
-- Used by: Dashboard status breakdown (count by stage)
-- Query: SELECT COUNT(*) FROM fields_field WHERE stage = 'growing';

CREATE INDEX idx_fields_field_assigned_to ON fields_field(assigned_to_id);
-- Used by: Agent field listing
-- Query: SELECT * FROM fields_field WHERE assigned_to_id = 2;

CREATE INDEX idx_fields_field_created_by ON fields_field(created_by_id);
-- Used by: Admin field listing (filter by creator)

CREATE INDEX idx_fields_field_created_at ON fields_field(created_at);
-- Used by: Recent fields, pagination
```

### Update Indexes

```sql
CREATE INDEX idx_updates_fieldupdate_created_at ON updates_fieldupdate(created_at DESC);
-- Used by: Recent updates dashboard
-- Query: SELECT * FROM updates_fieldupdate ORDER BY created_at DESC LIMIT 10;

CREATE INDEX idx_updates_fieldupdate_field_created ON updates_fieldupdate(field_id, created_at DESC);
-- Used by: Field-specific history (composite index)
-- Query: SELECT * FROM updates_fieldupdate WHERE field_id = 1 ORDER BY created_at DESC;
```

---

## Relationships & Constraints

### Foreign Key Relationships

```sql
-- User → Field (created_by)
ALTER TABLE fields_field
ADD CONSTRAINT fk_fields_field_created_by
FOREIGN KEY (created_by_id) REFERENCES accounts_user(id) ON DELETE CASCADE;
-- If user deleted, all their fields are deleted

-- User → Field (assigned_to)
ALTER TABLE fields_field
ADD CONSTRAINT fk_fields_field_assigned_to
FOREIGN KEY (assigned_to_id) REFERENCES accounts_user(id) ON DELETE SET NULL;
-- If agent deleted, fields are unassigned (not deleted)

-- Field → FieldUpdate
ALTER TABLE updates_fieldupdate
ADD CONSTRAINT fk_updates_fieldupdate_field
FOREIGN KEY (field_id) REFERENCES fields_field(id) ON DELETE CASCADE;
-- If field deleted, all updates are deleted

-- User → FieldUpdate (agent)
ALTER TABLE updates_fieldupdate
ADD CONSTRAINT fk_updates_fieldupdate_agent
FOREIGN KEY (agent_id) REFERENCES accounts_user(id) ON DELETE SET NULL;
-- If agent deleted, update record kept with agent_id = NULL
```

### Check Constraints

```sql
-- Valid stages only
ALTER TABLE fields_field
ADD CONSTRAINT check_fields_field_stage
CHECK (stage IN ('planted', 'growing', 'ready', 'harvested'));

ALTER TABLE updates_fieldupdate
ADD CONSTRAINT check_updates_fieldupdate_stage
CHECK (stage IN ('planted', 'growing', 'ready', 'harvested'));

-- Valid roles only
ALTER TABLE accounts_user
ADD CONSTRAINT check_accounts_user_role
CHECK (role IN ('admin', 'agent'));
```

---

## Query Examples

### Common Queries

#### Get all fields assigned to an agent

```sql
SELECT f.* 
FROM fields_field f
WHERE f.assigned_to_id = 2
ORDER BY f.created_at DESC;
```

**Index used:** `idx_fields_field_assigned_to`

#### Get field stage breakdown for dashboard

```sql
SELECT 
    stage,
    COUNT(*) as count
FROM fields_field
GROUP BY stage;
```

**Index used:** `idx_fields_field_stage`

#### Get recent updates (last 10)

```sql
SELECT u.*
FROM updates_fieldupdate u
ORDER BY u.created_at DESC
LIMIT 10;
```

**Index used:** `idx_updates_fieldupdate_created_at`

#### Get update history for a field

```sql
SELECT u.*
FROM updates_fieldupdate u
WHERE u.field_id = 1
ORDER BY u.created_at DESC;
```

**Index used:** `idx_updates_fieldupdate_field_created`

#### Get all agents

```sql
SELECT u.*
FROM accounts_user u
WHERE u.role = 'agent'
ORDER BY u.first_name;
```

**Index used:** `idx_accounts_user_role`

#### Get fields at risk (planted >10 days ago in planted stage)

```sql
SELECT f.*
FROM fields_field f
WHERE f.stage = 'planted'
AND f.planting_date < CURRENT_DATE - INTERVAL '10 days';
```

**Index used:** `idx_fields_field_stage`

---

## Data Integrity

### Constraints Enforced

1. **Primary Keys** — No duplicate IDs
2. **Unique Constraints** — `email` and `username` are unique per user
3. **NOT NULL Constraints** — Required fields always have values
4. **Check Constraints** — `stage` and `role` only have valid values
5. **Referential Integrity** — Foreign keys prevent orphaned records
6. **Cascade Deletes** — Deleting admin deletes their fields + updates
7. **Set NULL** — Deleting agent unassigns their fields (not deleted)

### No Updates to Updates

The `updates_fieldupdate` table is append-only. Application code prevents:
- `UPDATE updates_fieldupdate ...` (will raise error)
- `DELETE FROM updates_fieldupdate ...` (will raise error)

### Transaction ACID Properties

All multi-step operations use transactions:

```sql
BEGIN TRANSACTION;
  -- Update field stage
  UPDATE fields_field SET stage = 'growing' WHERE id = 1;
  
  -- Create audit log entry
  INSERT INTO updates_fieldupdate (field_id, agent_id, stage, notes) 
  VALUES (1, 2, 'growing', 'Growth phase started');
COMMIT;  -- Both succeed or both fail
```

If either step fails, entire transaction rolls back (no partial updates).

---

## Performance Considerations

### Query Optimization

1. **Use indexed columns in WHERE clauses**
   ```sql
   -- Fast (uses idx_fields_field_stage)
   SELECT * FROM fields_field WHERE stage = 'growing';
   
   -- Slow (no index, full table scan)
   SELECT * FROM fields_field WHERE crop_type = 'Maize';
   ```

2. **Pagination for large result sets**
   ```sql
   -- Fast (limited result set)
   SELECT * FROM updates_fieldupdate ORDER BY created_at DESC LIMIT 10;
   
   -- Slow (full table scan)
   SELECT * FROM updates_fieldupdate;
   ```

3. **Use composite indexes for multi-column queries**
   ```sql
   -- Fast (uses idx_updates_fieldupdate_field_created)
   SELECT * FROM updates_fieldupdate 
   WHERE field_id = 1 
   ORDER BY created_at DESC;
   ```

### Expected Sizes

At scale:
- **Users:** ~100-1,000 users
- **Fields:** ~1,000-10,000 active fields
- **Updates:** ~10,000-100,000 log entries

With proper indexes, all queries should complete in <100ms.

### Backup Strategy

```bash
# Full backup
pg_dump smartseason > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore from backup
psql smartseason < backup_20260421_101500.sql
```

---

## Related Documentation

- [API.md](./API.md) — How data flows through endpoints
- [ARCHITECTURE.md](./ARCHITECTURE.md) — Model design and services
- [SETUP.md](./SETUP.md) — Database installation steps
