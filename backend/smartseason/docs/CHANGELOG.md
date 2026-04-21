# Changelog

All notable changes to the Smart Season Monitor backend are documented in this file. Follows [Semantic Versioning](https://semver.org/).

---

## [1.0.0] — 2026-04-21

### Initial Release ✨

**Smart Season Monitor** backend goes live with full feature set for agricultural field monitoring.

### Added

#### Core Features
- ✅ **Field Lifecycle Management** — Track fields through 4-stage progression (planted → growing → ready → harvested)
- ✅ **Automated Status Computation** — Compute field health status based on elapsed days and current stage
  - `active` — Field progressing normally
  - `at_risk` — Field overdue for stage transition
  - `completed` — Field reached harvested stage
- ✅ **Agent Assignment** — Assign fields to agents for monitoring and updates
- ✅ **Immutable Audit Trail** — Append-only update log with full traceability
- ✅ **Dashboard Analytics** — Real-time aggregation of field statistics and summaries

#### Authentication & Authorization
- ✅ **JWT Token Authentication** — 60-minute access tokens, 7-day refresh tokens
- ✅ **Role-Based Access Control (RBAC)** — Two roles: admin (full access) and agent (own fields only)
- ✅ **Token Blacklisting** — Secure logout with token invalidation
- ✅ **Email-based Login** — Authenticate using email (not username)

#### API Endpoints (15 total)
- ✅ `POST /api/v1/auth/login/` — Authenticate and receive tokens
- ✅ `POST /api/v1/auth/token/refresh/` — Refresh access token
- ✅ `POST /api/v1/auth/logout/` — Logout and blacklist refresh token
- ✅ `GET /api/v1/users/` — List all users (admin only)
- ✅ `GET /api/v1/users/me/` — Get current user profile
- ✅ `GET /api/v1/fields/` — List fields (admin: all; agent: assigned)
- ✅ `POST /api/v1/fields/` — Create field (admin only)
- ✅ `GET /api/v1/fields/{id}/` — Get field detail
- ✅ `PATCH /api/v1/fields/{id}/` — Update field metadata (admin only)
- ✅ `DELETE /api/v1/fields/{id}/` — Delete field (admin only)
- ✅ `POST /api/v1/fields/{id}/assign/` — Assign field to agent (admin only)
- ✅ `POST /api/v1/fields/{id}/update-stage/` — Transition field to next stage
- ✅ `GET /api/v1/updates/` — List field update log (read-only)
- ✅ `GET /api/v1/dashboard/` — Get aggregated field statistics
- ✅ `GET /api/v1/dashboard/agents/` — List agents (admin only)

#### Database Models
- ✅ **User** — Custom AUTH_USER_MODEL with role-based access control
- ✅ **Field** — Core domain model with computed status property
- ✅ **FieldUpdate** — Immutable audit trail of stage transitions

#### Testing & Quality Assurance
- ✅ **Comprehensive Test Suite** — 46 tests across all endpoints and services
  - 8 authentication tests
  - 13 field CRUD and stage transition tests
  - 25 additional tests for edge cases and permissions
- ✅ **Test Database** — Isolated test_smartseason DB with auto-cleanup
- ✅ **Factory Fixtures** — factory-boy factories for consistent test data
- ✅ **Mock Authentication** — admin_client, agent_client fixtures for endpoint testing

#### Documentation
- ✅ **README.md** — Quick start and system overview
- ✅ **API.md** — Comprehensive API reference with examples
- ✅ **ARCHITECTURE.md** — System design, models, and service layer
- ✅ **SETUP.md** — Installation and configuration guide
- ✅ **TESTING.md** — Testing strategy and examples
- ✅ **DATABASE.md** — Schema design and relationships
- ✅ **DEPLOYMENT.md** — Production deployment guide
- ✅ **CHANGELOG.md** — Version history

#### Infrastructure
- ✅ **Django 6.0+** — Latest Django with async support ready
- ✅ **PostgreSQL 14+** — Production-grade relational database
- ✅ **DRF 3.17+** — Latest REST Framework with schema generation
- ✅ **python-decouple** — Environment-based configuration (.env)
- ✅ **CORS Middleware** — Cross-origin request support for frontend
- ✅ **pytest Integration** — Test runner with database transaction isolation

#### Demo & Seeding
- ✅ **seed_demo Command** — Ready-to-use dataset for development
  - 3 users (1 admin + 2 agents)
  - 8 fields with various stages and assignments
  - 6 update log entries

### Test Results
- ✅ **46/46 tests passing**
- ✅ **100% endpoint coverage** — All 15 endpoints tested live
- ✅ **100% role-based access control** — Permission checks validated
- ✅ **Stage transition validation** — Linear order enforced, skipping blocked
- ✅ **Data immutability** — Update log append-only verified

---

## [1.0.1] — Frontend Integration

### Frontend Connected

The React frontend has been fully connected to the backend API. All endpoints are now consumed by live UI components.

#### Authentication
- Login page uses `POST /api/v1/auth/login/` with email-based credentials
- JWT access token stored in `localStorage` (`ss_access`); refresh token in `ss_refresh`
- Auto-refresh: expired 401 responses silently retry after calling `POST /api/v1/auth/token/refresh/`
- Logout calls `POST /api/v1/auth/logout/` to blacklist the refresh token
- Auth state validated on app load via `GET /api/v1/users/me/`

#### Pages Connected to API
- **Dashboard (`/`)** — Consumes `GET /api/v1/dashboard/` and `GET /api/v1/fields/`; displays live stats, stage distribution, recent updates, and field overview table
- **Fields (`/fields`)** — Full CRUD via `GET /api/v1/fields/`, `POST /api/v1/fields/`, `PATCH /api/v1/fields/{id}/`, `POST /api/v1/fields/{id}/assign/`, `POST /api/v1/fields/{id}/update-stage/`; admin-only actions gated by role
- **Agents (`/agents`)** — Consumes `GET /api/v1/dashboard/agents/` and `GET /api/v1/fields/`; shows assigned field count per agent; `agent` role users are redirected away
- **Update Log (`/updates`)** — Consumes `GET /api/v1/updates/` with `?page=N` pagination; "Load more" appends results

#### Frontend Stack
- React 19 + Vite, TanStack Router (file-based), TanStack Query v5, shadcn/ui + Radix UI
- No axios — native `fetch` wrapper with Bearer header injection
- Role-based UI: `admin` sees full controls; `agent` sees own assigned fields only

---

## Versioning

### Version Format: MAJOR.MINOR.PATCH
- **MAJOR** — Breaking API changes (e.g., endpoint removal, schema changes)
- **MINOR** — New features, backwards compatible (e.g., new endpoint, new field)
- **PATCH** — Bug fixes, no API changes (e.g., validation fix, performance improvement)

### Release Cadence
- **v1.0.0+** — Quarterly releases with feature updates
- **Hotfixes** — Released as needed for critical bugs

---

## Upcoming Features (Roadmap)

### v1.1.0 (Q3 2026)
- [ ] **Batch operations** — Update multiple fields in one request
- [ ] **Field history** — View historical stage timeline for a field
- [ ] **Agent workload** — Dashboard metric showing fields per agent
- [ ] **Alerts** — Notify agents of at-risk fields
- [ ] **Field templates** — Pre-defined field configurations by crop type

### v1.2.0 (Q4 2026)
- [ ] **Image uploads** — Attach photos to field updates
- [ ] **Geolocation** — GPS coordinates for fields
- [ ] **Weather integration** — Real-time weather data by field location
- [ ] **Predictive analytics** — ML-based crop health predictions

### v2.0.0 (2027)
- [ ] **Multi-tenancy** — Support multiple organizations
- [ ] **Advanced RBAC** — Custom roles with granular permissions
- [ ] **API Keys** — Service-to-service authentication
- [ ] **Webhooks** — Event-driven integrations
- [ ] **GraphQL** — GraphQL API alongside REST

---

## Known Issues & Limitations

### Current Limitations
1. **Single Organization** — System designed for single-tenant deployment
2. **No Image Upload** — Field updates are text-only
3. **No Geolocation** — Fields tracked by name only, no GPS coordinates
4. **No Real-time Notifications** — Dashboard must be manually refreshed
5. **No Batch Operations** — Updates must be submitted one field at a time

### Known Bugs
- None reported in v1.0.0

### Configuration Notes
- **Status Timeline** — Hardcoded in `FieldStatusService.compute_status()`. Plan to make configurable in v1.1.0.
- **Pagination** — Default 10 items per page. Can be overridden with `?page_size=20`.
- **Timezone** — System uses UTC. Planting date should be in local timezone before submission.

---

## Migration Guide

### Upgrading to Future Versions

When upgrading between versions, always:

1. **Backup database**
   ```bash
   pg_dump smartseason > backup_$(date +%Y%m%d).sql
   ```

2. **Run migrations**
   ```bash
   python manage.py migrate --settings=config.settings.development
   ```

3. **Run tests**
   ```bash
   pytest --ds=config.settings.development -v
   ```

4. **Re-seed demo data (if needed)**
   ```bash
   python manage.py seed_demo --settings=config.settings.development
   ```

---

## Support & Reporting Issues

### Reporting Bugs
1. Check [Known Issues & Limitations](#known-issues--limitations) section
2. Reproduce the issue
3. Create an issue with:
   - Steps to reproduce
   - Expected behavior
   - Actual behavior
   - Stack trace (if applicable)

### Version Support
- **v1.0.0+** — Full support
- **v0.x** — Not released publicly

---

## Contributors

- **Initial Release (v1.0.0)** — Smart Season Monitor Development Team

---

## License

See LICENSE file at project root.
