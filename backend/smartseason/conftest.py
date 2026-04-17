import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Role, User
from apps.fields.models import Field, Stage

import datetime


# ---------------------------------------------------------------------------
# User fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_user(db):
    user = User.objects.create_user(
        username="admin",
        email="admin@smartseason.com",
        password="Admin@1234",
        role=Role.ADMIN,
    )
    return user


@pytest.fixture
def agent_user(db):
    user = User.objects.create_user(
        username="agent1",
        email="agent1@smartseason.com",
        password="Agent@1234",
        role=Role.AGENT,
    )
    return user


@pytest.fixture
def another_agent(db):
    user = User.objects.create_user(
        username="agent2",
        email="agent2@smartseason.com",
        password="Agent@1234",
        role=Role.AGENT,
    )
    return user


# ---------------------------------------------------------------------------
# Field fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def field_assigned(db, admin_user, agent_user):
    return Field.objects.create(
        name="Test Field A",
        crop_type="Maize",
        planting_date=datetime.date.today() - datetime.timedelta(days=5),
        stage=Stage.PLANTED,
        assigned_to=agent_user,
        created_by=admin_user,
    )


@pytest.fixture
def field_unassigned(db, admin_user):
    return Field.objects.create(
        name="Test Field B",
        crop_type="Wheat",
        planting_date=datetime.date.today() - datetime.timedelta(days=3),
        stage=Stage.PLANTED,
        assigned_to=None,
        created_by=admin_user,
    )


# ---------------------------------------------------------------------------
# Authenticated API clients
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_client(admin_user):
    client = APIClient()
    refresh = RefreshToken.for_user(admin_user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    return client


@pytest.fixture
def agent_client(agent_user):
    client = APIClient()
    refresh = RefreshToken.for_user(agent_user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    return client


@pytest.fixture
def another_agent_client(another_agent):
    client = APIClient()
    refresh = RefreshToken.for_user(another_agent)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    return client


@pytest.fixture
def anon_client():
    return APIClient()
