# Setup & Installation Guide

Complete step-by-step instructions for setting up the Smart Season Monitor backend locally.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Start (5 minutes)](#quick-start-5-minutes)
3. [Detailed Setup](#detailed-setup)
4. [Environment Configuration](#environment-configuration)
5. [Database Setup](#database-setup)
6. [Verification](#verification)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements

- **OS:** Windows, macOS, or Linux
- **Python:** 3.11 or higher
- **PostgreSQL:** 14 or higher
- **Git:** Latest version
- **RAM:** 2 GB minimum (4 GB recommended)
- **Disk:** 500 MB free space

### Check Your System

```bash
# Check Python version
python --version
# Expected: Python 3.11.x or higher

# Check PostgreSQL version
psql --version
# Expected: psql (PostgreSQL) 14.x or higher

# Check Git version
git --version
# Expected: git version 2.x or higher
```

---

## Quick Start (5 minutes)

### 1. Clone Repository

```bash
git clone https://github.com/Chiqo-ke/smart-season-monitor.git
cd smart-season-monitor/backend/smartseason
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
cp .env.example .env
# Edit .env with your database password
```

### 5. Setup Database

```bash
psql -U postgres -c "CREATE DATABASE smartseason;"
python manage.py migrate --settings=config.settings.development
python manage.py seed_demo --settings=config.settings.development
```

### 6. Run Server

```bash
python manage.py runserver --settings=config.settings.development
```

✅ Backend is now running at **http://localhost:8000/**

---

## Detailed Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/Chiqo-ke/smart-season-monitor.git
cd smart-season-monitor
```

Directory structure:
```
smart-season-monitor/
├── backend/
│   └── smartseason/      ← Work here
├── frontend/             ← Future
└── README.md
```

### Step 2: Navigate to Backend

```bash
cd backend/smartseason
pwd  # Verify you're in the right directory
# Output should end with: .../backend/smartseason
```

### Step 3: Create Virtual Environment

A virtual environment isolates project dependencies from system Python.

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

**Verification:**
```bash
# Prompt should show (.venv) prefix
# which python should point to .venv directory
which python
# Windows: where python
```

### Step 4: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Expected output:** "Successfully installed" for ~20+ packages

**Key packages installed:**
- Django 6.0.4
- djangorestframework 3.17.1
- djangorestframework-simplejwt 5.5.1
- postgresql-client (psycopg2-binary)
- pytest, pytest-django, factory-boy

### Step 5: Create PostgreSQL Database

Open PostgreSQL command line:

```bash
# Windows
psql -U postgres

# macOS / Linux
psql -U postgres
```

Inside psql:

```sql
CREATE DATABASE smartseason;
CREATE DATABASE test_smartseason;
\q
```

**Verification:**
```bash
psql -U postgres -l
# Should show "smartseason" and "test_smartseason" in database list
```

### Step 6: Configure Environment Variables

Copy the template:
```bash
cp .env.example .env
```

Edit `.env` with your PostgreSQL password:

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=smartseason
DB_USER=postgres
DB_PASSWORD=YOUR_POSTGRES_PASSWORD  # ← Change this
DB_HOST=localhost
DB_PORT=5432

CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8081
```

**Notes:**
- Never commit `.env` to Git (it's in `.gitignore`)
- Use `.env.example` as template for other developers
- Keep `DEBUG=True` locally; set `False` in production

### Step 7: Apply Migrations

Migrations set up the database schema (tables, indexes, constraints).

```bash
python manage.py migrate --settings=config.settings.development
```

**Expected output:**
```
Operations to perform:
  Apply all migrations: ...
  Running migrations:
    Applying accounts.0001_initial... OK
    Applying accounts.0002_user_role... OK
    ...
```

**Verify migrations:**
```bash
# Connect to database
psql -U postgres -d smartseason

# List tables
\dt

# You should see: accounts_user, fields_field, updates_fieldupdate, etc.
\q
```

### Step 8: Seed Demo Data (Optional)

Populate the database with sample users, fields, and updates:

```bash
python manage.py seed_demo --settings=config.settings.development
```

**Expected output:**
```
Creating users...
Created admin@smartseason.com (admin)
Created agent1@smartseason.com (agent)
Created agent2@smartseason.com (agent)

Creating fields...
Created 8 fields

Creating updates...
Created 6 field updates

Demo data seeded successfully!
```

**Demo credentials:**

| Role | Email | Password |
|---|---|---|
| Admin | `admin@smartseason.com` | `Admin@1234` |
| Agent | `agent1@smartseason.com` | `Agent@1234` |
| Agent | `agent2@smartseason.com` | `Agent@1234` |

---

## Environment Configuration

### File: `.env`

```env
# Django Settings
SECRET_KEY=django-insecure-key-replace-in-production
DEBUG=True                              # Set False in production
ALLOWED_HOSTS=localhost,127.0.0.1

# PostgreSQL Database
DB_ENGINE=django.db.backends.postgresql
DB_NAME=smartseason                    # Database name
DB_USER=postgres                       # PostgreSQL user
DB_PASSWORD=yourpassword               # PostgreSQL password
DB_HOST=localhost                      # PostgreSQL host
DB_PORT=5432                           # PostgreSQL port

# CORS (Cross-Origin Resource Sharing)
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8081

# JWT Configuration (optional, defaults in settings)
# JWT_ALGORITHM=HS256
# JWT_ACCESS_TOKEN_LIFETIME_MINUTES=60
# JWT_REFRESH_TOKEN_LIFETIME_DAYS=7
```

### Configuration Precedence

1. **Environment variables (.env)** — Highest priority
2. **Settings file (config/settings/base.py)** — Default values
3. **System environment** — If no .env file

### Production Configuration

For production, create `.env.production`:

```env
DEBUG=False
SECRET_KEY=your-strong-secret-key-generate-with-django-secret-key-gen
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

DB_NAME=smartseason_prod
DB_USER=smartseason_db_user
DB_PASSWORD=very-strong-password
DB_HOST=db.yourdomain.com
DB_PORT=5432

CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
```

---

## Database Setup

### PostgreSQL Installation

#### Windows
1. Download from [postgresql.org](https://www.postgresql.org/download/windows/)
2. Run installer and follow prompts
3. Remember the password you set for `postgres` user
4. Verify: `psql --version`

#### macOS
```bash
brew install postgresql@16
brew services start postgresql
```

#### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
```

### Initial PostgreSQL Setup

```bash
# Login as postgres user
psql -U postgres

# Inside psql, create databases
CREATE DATABASE smartseason;
CREATE DATABASE test_smartseason;

# Verify
\l

# Exit
\q
```

### Reset Database (Development)

If you need to start fresh:

```bash
# Drop and recreate
psql -U postgres -c "DROP DATABASE smartseason;"
psql -U postgres -c "CREATE DATABASE smartseason;"

# Re-apply migrations
python manage.py migrate --settings=config.settings.development

# Re-seed demo data
python manage.py seed_demo --settings=config.settings.development
```

---

## Verification

### 1. Test Python Environment

```bash
python -c "import django; print(django.__version__)"
# Expected: 6.0.4
```

### 2. Test Database Connection

```bash
python manage.py dbshell --settings=config.settings.development
# Should connect to smartseason database
\q
```

### 3. Run Tests

```bash
python -m pytest --ds=config.settings.development -v
# Expected: 46 passed in X.XXs
```

### 4. Start Development Server

```bash
python manage.py runserver --settings=config.settings.development
# Expected: Starting development server at http://127.0.0.1:8000/
```

### 5. Test API (in another terminal)

```bash
curl http://localhost:8000/api/v1/auth/login/ \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@smartseason.com","password":"Admin@1234"}'

# Expected: JSON with access, refresh, user
```

---

## Troubleshooting

### Issue: "No module named 'django'"

**Solution:** Activate virtual environment and reinstall

```bash
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### Issue: "FATAL: Ident authentication failed for user 'postgres'"

**Solution:** PostgreSQL is not running

```bash
# Windows
net start postgresql-x64-14  # or your version

# macOS
brew services start postgresql

# Linux
sudo systemctl start postgresql
```

### Issue: "database 'smartseason' does not exist"

**Solution:** Create the database

```bash
psql -U postgres -c "CREATE DATABASE smartseason;"
```

### Issue: "FATAL: password authentication failed for user 'postgres'"

**Solution:** Check `.env` file has correct password

```bash
# Test connection
psql -U postgres -h localhost -d smartseason -c "SELECT 1;"
```

### Issue: "ModuleNotFoundError: No module named 'psycopg2'"

**Solution:** Reinstall PostgreSQL adapter

```bash
pip install psycopg2-binary --force-reinstall
```

### Issue: Tests fail with "Connection refused"

**Solution:** PostgreSQL not running, or test database not created

```bash
# Start PostgreSQL
psql -U postgres -c "CREATE DATABASE test_smartseason;"

# Run tests again
python -m pytest --ds=config.settings.development -v
```

### Issue: "Secret key has expired or is invalid"

**Solution:** Generate new SECRET_KEY in `.env`

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# Copy output and paste into SECRET_KEY in .env
```

### Debug Mode

Enable debug logging:

```bash
export DJANGO_DEBUG=True
python manage.py runserver --settings=config.settings.development --verbosity 3
```

---

## Next Steps

After successful setup:

1. **Read [API.md](./API.md)** — Learn the available endpoints
2. **Run tests** — Ensure everything works: `pytest --ds=config.settings.development -v`
3. **Test endpoints** — Use Postman, curl, or the test scripts
4. **Review [ARCHITECTURE.md](./ARCHITECTURE.md)** — Understand the system design
5. **Start frontend** — Set up React app in `frontend/` folder

---

## Additional Resources

- [Django Documentation](https://docs.djangoproject.com/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [pytest Documentation](https://docs.pytest.org/)
