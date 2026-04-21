# Testing Guide

Comprehensive guide to testing the Smart Season Monitor backend using pytest.

---

## Table of Contents

1. [Overview](#overview)
2. [Test Structure](#test-structure)
3. [Running Tests](#running-tests)
4. [Writing Tests](#writing-tests)
5. [Test Examples](#test-examples)
6. [Coverage & Best Practices](#coverage--best-practices)
7. [Debugging Tests](#debugging-tests)

---

## Overview

The test suite covers:

- **46 total tests** — All passing ✅
- **Authentication** — JWT login, refresh, logout
- **CRUD operations** — Field creation, reading, updating, deletion
- **Custom actions** — Stage transitions, agent assignments
- **Permissions** — Admin vs. agent access control
- **Business logic** — Linear stage validation, status computation
- **Edge cases** — Invalid transitions, authorization failures

### Test Statistics

```
Total Tests: 46
├── accounts/tests/test_auth.py: 8 tests
├── fields/tests/test_fields.py: 13 tests
├── updates/tests/test_updates.py: 10 tests
└── dashboard/tests/test_dashboard.py: 15 tests

Status: ✅ All passing (46 passed in ~240 seconds)
```

---

## Test Structure

### Directory Layout

```
backend/smartseason/
├── conftest.py                          # Shared fixtures
├── apps/
│   ├── accounts/
│   │   └── tests/
│   │       ├── __init__.py
│   │       └── test_auth.py             # Authentication tests
│   ├── fields/
│   │   └── tests/
│   │       ├── __init__.py
│   │       └── test_fields.py           # Field CRUD + stage tests
│   ├── updates/
│   │   └── tests/
│   │       ├── __init__.py
│   │       └── test_updates.py          # Update log tests
│   └── dashboard/
│       └── tests/
│           ├── __init__.py
│           └── test_dashboard.py        # Dashboard endpoint tests
```

### Test Database

- **Name:** `test_smartseason` (created automatically by pytest)
- **Isolation:** Each test runs in a transaction that is rolled back
- **Speed:** In-memory SQLite possible (see conftest.py)
- **Cleanup:** Automatic after each test

---

## Running Tests

### Run All Tests

```bash
cd backend/smartseason
python -m pytest --ds=config.settings.development -v
```

**Expected output:**
```
================================ test session starts =================================
platform win32 -- Python 3.13.0, pytest-9.0.3, py-1.14.0, pluggy-1.1.1
django: version 6.0.4, pluggy: 1.5.0
cachedir: .pytest_cache
rootdir: /path/to/backend/smartseason, configfile: pytest.ini
collected 46 items

apps/accounts/tests/test_auth.py::TestLogin::test_login_with_valid_credentials PASSED
apps/accounts/tests/test_auth.py::TestLogin::test_login_with_invalid_password PASSED
...
================================ 46 passed in 238.55s =================================
```

### Run Specific Test File

```bash
python -m pytest apps/accounts/tests/test_auth.py --ds=config.settings.development -v
```

### Run Specific Test Class

```bash
python -m pytest apps/accounts/tests/test_auth.py::TestLogin --ds=config.settings.development -v
```

### Run Specific Test Method

```bash
python -m pytest apps/accounts/tests/test_auth.py::TestLogin::test_login_with_valid_credentials --ds=config.settings.development -v
```

### Run with Coverage

```bash
pip install pytest-cov
python -m pytest --ds=config.settings.development --cov=apps --cov-report=html
# Opens htmlcov/index.html in browser for coverage details
```

### Run with Output Capture

```bash
# Show print statements
python -m pytest --ds=config.settings.development -v -s

# Show only failed test output
python -m pytest --ds=config.settings.development -v --tb=short
```

### Run in Parallel (Faster)

```bash
pip install pytest-xdist
python -m pytest --ds=config.settings.development -n auto
```

---

## Writing Tests

### Test File Template

```python
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.fields.models import Field

User = get_user_model()


@pytest.mark.django_db
class TestFieldCreation:
    """Tests for field creation endpoint."""
    
    def setup_method(self):
        """Setup before each test."""
        self.client = APIClient()
        self.admin = User.objects.create_user(
            email="admin@test.com",
            password="password123",
            role="admin"
        )
    
    def test_admin_can_create_field(self):
        """Test that admin can create a new field."""
        self.client.force_authenticate(user=self.admin)
        
        response = self.client.post("/api/v1/fields/", {
            "name": "Test Field",
            "crop_type": "Maize",
            "planting_date": "2026-04-01"
        })
        
        assert response.status_code == 201
        assert response.data["name"] == "Test Field"
```

### Fixtures from conftest.py

Available fixtures (already defined):

```python
# Users
admin_user        # Admin user object
agent_user        # Agent user object
another_agent     # Second agent user object

# Authenticated Clients
admin_client      # APIClient authenticated as admin
agent_client      # APIClient authenticated as agent
another_agent_client  # APIClient authenticated as second agent
anon_client       # Unauthenticated APIClient

# Fields
field_assigned    # Field assigned to agent_user
field_unassigned  # Field not assigned to anyone
```

### Using Fixtures

```python
@pytest.mark.django_db
def test_agent_sees_only_assigned_fields(agent_client, field_assigned, field_unassigned):
    """Test that agent can only see their assigned fields."""
    response = agent_client.get("/api/v1/fields/")
    
    # Should see only assigned field
    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["id"] == field_assigned.id
```

### Assertions

Common assertion patterns:

```python
# Status codes
assert response.status_code == 200
assert response.status_code in [200, 201]

# Response data
assert response.data["name"] == "Expected Name"
assert "id" in response.data
assert len(response.data["results"]) == 3

# Database
assert Field.objects.count() == 5
assert Field.objects.filter(stage="growing").exists()
assert not Field.objects.filter(stage="invalid").exists()

# Exceptions
with pytest.raises(ValidationError):
    field.stage = "invalid"
    field.full_clean()
```

---

## Test Examples

### Example 1: Authentication Test

```python
@pytest.mark.django_db
class TestLogin:
    def test_login_with_valid_credentials(self):
        """Test successful login."""
        User.objects.create_user(
            email="admin@test.com",
            password="password123",
            role="admin"
        )
        
        client = APIClient()
        response = client.post("/api/v1/auth/login/", {
            "email": "admin@test.com",
            "password": "password123"
        })
        
        assert response.status_code == 200
        assert "access" in response.data
        assert "refresh" in response.data
        assert response.data["user"]["role"] == "admin"
    
    def test_login_with_invalid_password(self):
        """Test login with wrong password."""
        User.objects.create_user(
            email="admin@test.com",
            password="password123",
            role="admin"
        )
        
        client = APIClient()
        response = client.post("/api/v1/auth/login/", {
            "email": "admin@test.com",
            "password": "wrongpassword"
        })
        
        assert response.status_code == 401
```

### Example 2: Field Stage Transition Test

```python
@pytest.mark.django_db
def test_linear_stage_transition(admin_client, field_assigned):
    """Test that stage transitions must be linear."""
    # Valid transition: planted → growing
    response = admin_client.post(
        f"/api/v1/fields/{field_assigned.id}/update-stage/",
        {"stage": "growing", "notes": "Growth started"}
    )
    assert response.status_code == 201
    
    # Invalid: try to skip to ready (should be growing → ready)
    response = admin_client.post(
        f"/api/v1/fields/{field_assigned.id}/update-stage/",
        {"stage": "ready"}
    )
    assert response.status_code == 400
```

### Example 3: Permission Test

```python
@pytest.mark.django_db
def test_agent_cannot_create_field(agent_client):
    """Test that agents cannot create fields."""
    response = agent_client.post("/api/v1/fields/", {
        "name": "New Field",
        "crop_type": "Maize",
        "planting_date": "2026-04-01"
    })
    
    assert response.status_code == 403
```

### Example 4: Status Computation Test

```python
@pytest.mark.django_db
def test_field_status_computation(admin_client, field_assigned):
    """Test that field status is computed correctly."""
    response = admin_client.get(f"/api/v1/fields/{field_assigned.id}/")
    
    assert response.status_code == 200
    assert response.data["status"] in ["active", "at_risk", "completed"]
```

---

## Coverage & Best Practices

### Achieving High Coverage

1. **Test Happy Path** — Normal operation, expected success
2. **Test Edge Cases** — Boundary conditions, invalid input
3. **Test Error Paths** — Validation failures, permission denials
4. **Test Business Rules** — Linear stages, computed properties

### Coverage Goals

- **Unit Tests:** Functions and services (aim for 90%+)
- **Integration Tests:** Endpoints and permissions (aim for 100%)
- **Overall:** 85%+ code coverage

### Best Practices

✅ **Do:**
- Use descriptive test names (`test_agent_cannot_delete_field`)
- Test one thing per test method
- Use fixtures to avoid repetition
- Use `@pytest.mark.django_db` for database access
- Use meaningful assertions with clear messages

❌ **Don't:**
- Make tests interdependent (each test should be independent)
- Make tests too slow (mock external calls)
- Test implementation details (test behavior instead)
- Ignore test failures (fix them immediately)

### Test Naming Convention

```
test_[action]_[subject]_[expected_result]

Examples:
test_admin_can_create_field
test_agent_cannot_delete_field
test_invalid_stage_transition_raises_error
test_field_status_is_computed_at_read_time
```

---

## Debugging Tests

### Print Debugging

```bash
# Show print statements during test run
python -m pytest --ds=config.settings.development -v -s
```

```python
def test_something(admin_client):
    response = admin_client.get("/api/v1/fields/")
    print(f"Response status: {response.status_code}")
    print(f"Response data: {response.data}")
    assert response.status_code == 200
```

### Using pdb (Python Debugger)

```python
def test_something(admin_client):
    response = admin_client.get("/api/v1/fields/")
    
    import pdb; pdb.set_trace()  # Execution will pause here
    # Now you can inspect variables: response, response.data, etc.
    
    assert response.status_code == 200
```

Run with:
```bash
python -m pytest --ds=config.settings.development -v -s --pdb
```

### View SQL Queries

```python
from django.test.utils import override_settings

@override_settings(DEBUG=True)
@pytest.mark.django_db
def test_something(admin_client):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    
    with CaptureQueriesContext(connection) as ctx:
        response = admin_client.get("/api/v1/fields/")
    
    print(f"Number of queries: {len(ctx)}")
    for query in ctx:
        print(query["sql"])
```

### Verbose Output

```bash
python -m pytest --ds=config.settings.development -vv
```

---

## Continuous Integration

### GitHub Actions Example

```yaml
# .github/workflows/tests.yml
name: Django Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_DB: test_smartseason
          POSTGRES_PASSWORD: postgres

    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: 3.11
      
      - run: pip install -r requirements.txt
      - run: python -m pytest --ds=config.settings.development -v
```

---

## Additional Resources

- [pytest Documentation](https://docs.pytest.org/)
- [pytest-django](https://pytest-django.readthedocs.io/)
- [Django Testing Guide](https://docs.djangoproject.com/en/6.0/topics/testing/)
- [REST Framework Testing](https://www.django-rest-framework.org/api-guide/testing/)
