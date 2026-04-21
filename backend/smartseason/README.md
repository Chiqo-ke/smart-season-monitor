# Smart Season Monitor — Backend API

A Django REST Framework backend for monitoring agricultural fields across growing seasons. It tracks field stage progression (planted → growing → ready → harvested), computes field health status, manages agent assignments, and provides a dashboard with aggregated metrics.

---

## Quick Links 📚

| Document | Purpose |
|----------|---------|
| [**docs/SETUP.md**](./docs/SETUP.md) | 📦 Installation & configuration (5-minute quick start) |
| [**docs/API.md**](./docs/API.md) | 🔌 Complete API reference (all 15 endpoints with examples) |
| [**docs/ARCHITECTURE.md**](./docs/ARCHITECTURE.md) | 🏛️ System design, models, services, and data flow |
| [**docs/DATABASE.md**](./docs/DATABASE.md) | 🗄️ Database schema, relationships, and queries |
| [**docs/TESTING.md**](./docs/TESTING.md) | ✅ Testing strategy (46 tests, pytest examples) |
| [**docs/DEPLOYMENT.md**](./docs/DEPLOYMENT.md) | 🚀 Production deployment (Azure, AWS, Linux) |
| [**docs/CHANGELOG.md**](./docs/CHANGELOG.md) | 📝 Version history and roadmap |

---

## Table of Contents

1. [What is Smart Season Monitor?](#what-is-smart-season-monitor)
2. [Key Features](#key-features)
3. [Tech Stack](#tech-stack)
4. [Quick Start](#quick-start)
5. [Project Structure](#project-structure)
6. [Demo Credentials](#demo-credentials)
7. [Key Concepts](#key-concepts)

---

## What is Smart Season Monitor?

Smart Season Monitor is a **REST API for agricultural field monitoring**. It helps agricultural teams track crop health and progression through the growing season:

- **Track field stages** — Monitor progression from planting through harvest
- **Automated status** — System computes field health based on elapsed time
- **Agent assignments** — Assign fields to field agents for monitoring
- **Audit trail** — Immutable log of all field updates
- **Dashboard analytics** — Real-time aggregated statistics

---

## Key Features

✅ **Field Lifecycle Management** — 4-stage progression (planted → growing → ready → harvested)  
✅ **Status Computation** — Automatic health status (active, at_risk, completed)  
✅ **Role-Based Access** — Admin (full) and Agent (own fields only)  
✅ **JWT Authentication** — Secure token-based access  
✅ **Immutable Audit Trail** — Append-only update log  
✅ **Dashboard Analytics** — Aggregated field statistics  
✅ **46 Passing Tests** — Full endpoint coverage  

---

## Tech Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Framework | Django | 6.0+ |
| API | Django REST Framework | 3.17+ |
| Database | PostgreSQL | 14+ |
| Auth | djangorestframework-simplejwt | 5.5+ |
| Testing | pytest + pytest-django | 9.0+ |
| Python | Python | 3.11+ |

---

## Quick Start

### 1. Clone & Setup (5 minutes)

```bash
# Clone repository
git clone https://github.com/Chiqo-ke/smart-season-monitor.git
cd smart-season-monitor/backend/smartseason

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# or: source .venv/bin/activate # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your PostgreSQL password
```

### 2. Setup Database

```bash
# Create database
psql -U postgres -c "CREATE DATABASE smartseason;"

# Apply migrations
python manage.py migrate --settings=config.settings.development

# Seed demo data (optional)
python manage.py seed_demo --settings=config.settings.development
```

### 3. Run Server

```bash
python manage.py runserver --settings=config.settings.development
```

✅ Backend is now running at **http://localhost:8000/**

**For complete setup instructions, see [docs/SETUP.md](./docs/SETUP.md)**

---

## Project Structure

```
backend/smartseason/
├── config/                  # Django configuration
│   ├── settings/           # base, development, production
│   └── urls.py
├── apps/
│   ├── accounts/           # Users, JWT auth
│   ├── fields/             # Core domain: fields
│   ├── updates/            # Immutable update log
│   └── dashboard/          # Analytics & aggregation
├── docs/                   # Complete documentation
│   ├── API.md             # API reference (all 15 endpoints)
│   ├── ARCHITECTURE.md    # System design & models
│   ├── DATABASE.md        # Schema & relationships
│   ├── SETUP.md           # Installation guide
│   ├── TESTING.md         # Testing strategy
│   ├── DEPLOYMENT.md      # Production deployment
│   └── CHANGELOG.md       # Version history
├── conftest.py            # pytest fixtures
├── manage.py
├── requirements.txt
└── README.md              # This file
```

---

## Demo Credentials

Available after running `python manage.py seed_demo`:

| Role | Email | Password |
|---|---|---|
| Admin | `admin@smartseason.com` | `Admin@1234` |
| Agent | `agent1@smartseason.com` | `Agent@1234` |
| Agent | `agent2@smartseason.com` | `Agent@1234` |

---

## Key Concepts

### Field Stages

Fields progress through a **linear, 4-stage lifecycle**:

```
planted → growing → ready → harvested
```

Transitions must happen in order (no skipping or reversing).

### Field Status

The system automatically computes each field's health status:

- **`active`** — Field is progressing normally
- **`at_risk`** — Field is overdue for next stage transition
- **`completed`** — Field has reached harvest

Status is computed at read-time (not stored in database).

### Roles & Permissions

| Role | Can Do | Cannot Do |
|------|--------|-----------|
| **admin** | Create/edit/delete fields, assign agents, view all data | (full access) |
| **agent** | View own assigned fields, update field stage | Create fields, delete fields, assign agents |

### Immutable Audit Trail

All field updates are recorded in an append-only log. Updates cannot be modified or deleted — they form a permanent audit trail of all stage transitions.

---

## Documentation

### Getting Started
- [**docs/SETUP.md**](./docs/SETUP.md) — Installation, configuration, and verification
- [**docs/API.md**](./docs/API.md) — All 15 endpoints with request/response examples

### Understanding the System
- [**docs/ARCHITECTURE.md**](./docs/ARCHITECTURE.md) — System design, models, services, data flow
- [**docs/DATABASE.md**](./docs/DATABASE.md) — Database schema, relationships, indexes

### Development
- [**docs/TESTING.md**](./docs/TESTING.md) — How to write and run tests (46 tests included)

### Operations
- [**docs/DEPLOYMENT.md**](./docs/DEPLOYMENT.md) — Deploying to Azure, AWS, or Linux servers
- [**docs/CHANGELOG.md**](./docs/CHANGELOG.md) — Version history and roadmap

---

## Running Tests

All 46 tests pass with full endpoint coverage:

```bash
cd backend/smartseason
python -m pytest --ds=config.settings.development -v
```

Expected output: ✅ **46 passed in ~240s**

See [docs/TESTING.md](./docs/TESTING.md) for detailed testing guide.

---

## API Overview

**Base URL:** `http://localhost:8000/api/v1/`

**15 endpoints covering:**
- 🔐 Authentication (login, refresh, logout)
- 👥 User management (list users, get profile)
- 🌾 Field CRUD (create, read, update, delete, assign)
- 📊 Field updates (view immutable audit log)
- 📈 Dashboard (statistics and aggregation)

For complete endpoint reference, see [docs/API.md](./docs/API.md).

---

## Support & Contributing

- **Issues:** Report bugs and request features via GitHub Issues
- **Questions:** Check the docs first — most questions are answered there
- **Contributing:** Follow the setup guide and run tests before submitting PRs

---

## License

See LICENSE file at project root.
