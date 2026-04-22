# SmartSeason Field Monitoring System

A full-stack web application for monitoring agricultural fields through the growing season. Field agents and admins can track crop stages, view health status, and get aggregated insights from a central dashboard.

---

## What's Inside

| Folder | What it is |
|--------|-----------|
| `backend/` | Django REST Framework API — handles all data, auth, and business logic |
| `frontend/` | React/Vite web app — the user interface (Git submodule) |

---

## How It Works

- **Admins** manage fields and user accounts, and can see everything across the system.
- **Agents** are assigned to specific fields and can update those fields' crop stages.
- Fields move through four stages: **Planted → Growing → Ready → Harvested**.
- The system automatically computes a health **status** for every field at read-time (never stored in the database):
  - **Active** — the field is progressing normally through its current stage.
  - **At Risk** — no field report has been submitted in the last 14 days, signalling the agent may have lost track of the field.
  - **Completed** — the field has reached the Harvested stage.
- Field agents submit periodic health reports (rating + optional notes) to keep fields out of At Risk status. Admins can see all fields; agents only see their assigned ones.
- Every stage change is logged permanently as an audit trail.
- A dashboard surfaces summary statistics in real time.

---

## Prerequisites

Before you start, make sure you have the following installed:

- **Python 3.11+**
- **PostgreSQL 14+**
- **Node.js 18+** (or [Bun](https://bun.sh/))
- **Git**

---

## Getting Started

### 1. Clone the repo (with the frontend submodule)

```bash
git clone --recurse-submodules https://github.com/Chiqo-ke/smart-season-monitor.git
cd smart-season-monitor
```

> If you already cloned without `--recurse-submodules`, run:
> ```bash
> git submodule update --init --recursive
> ```

---

### 2. Set up the backend

```bash
cd backend/smartseason

# Create and activate a virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Open .env and fill in your PostgreSQL credentials and a secret key

# Apply database migrations
python manage.py migrate --settings=config.settings.development

# (Optional) Load demo data
python manage.py seed_demo --settings=config.settings.development

# Start the backend server
python manage.py runserver --settings=config.settings.development
```

The API will be available at **http://localhost:8000/api/v1/**.

---

### 3. Set up the frontend

```bash
cd frontend

# Install dependencies
npm install
# or, if you prefer Bun:
bun install

# Start the dev server
npm run dev
# or:
bun run dev
```

The web app will be available at **http://localhost:5173/** (or the port shown in your terminal).

> Make sure the backend server is running first — the frontend talks to it at `http://localhost:8000`.

---

## Demo Accounts

After running `seed_demo`, you can log in with these credentials:

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@smartseason.com | Admin@1234 |
| Agent | agent1@smartseason.com | Agent@1234 |
| Agent | agent2@smartseason.com | Agent@1234 |

---

## Further Reading

| Document | Description |
|----------|-------------|
| [backend/smartseason/README.md](backend/smartseason/README.md) | Backend-specific setup and overview |
| [backend/smartseason/docs/API.md](backend/smartseason/docs/API.md) | Full API endpoint reference |
| [backend/smartseason/docs/SETUP.md](backend/smartseason/docs/SETUP.md) | Detailed backend setup guide |
| [backend/smartseason/docs/ARCHITECTURE.md](backend/smartseason/docs/ARCHITECTURE.md) | System design and data flow |
| [backend/smartseason/docs/DEPLOYMENT.md](backend/smartseason/docs/DEPLOYMENT.md) | Production deployment guide |

---

## License

See [LICENSE](LICENSE) for details.
