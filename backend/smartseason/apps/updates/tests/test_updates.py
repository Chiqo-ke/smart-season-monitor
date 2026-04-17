import pytest

from apps.updates.models import FieldUpdate


UPDATES_URL = "/api/v1/updates/"


def update_url(pk):
    return f"{UPDATES_URL}{pk}/"


def _create_update(field_assigned, agent_user):
    """Helper to create a FieldUpdate for tests."""
    return FieldUpdate.objects.create(
        field=field_assigned,
        agent=agent_user,
        stage="growing",
        notes="Test note",
    )


@pytest.mark.django_db
class TestFieldUpdateList:
    def test_admin_sees_all_updates(
        self, admin_client, field_assigned, agent_user, another_agent
    ):
        FieldUpdate.objects.create(
            field=field_assigned, agent=agent_user, stage="growing", notes="n1"
        )
        resp = admin_client.get(UPDATES_URL)
        assert resp.status_code == 200
        assert resp.json()["count"] >= 1

    def test_agent_sees_only_own_updates(
        self, agent_client, another_agent_client, field_assigned, agent_user, another_agent
    ):
        FieldUpdate.objects.create(
            field=field_assigned, agent=agent_user, stage="growing", notes="agent1 update"
        )
        # agent1 should see 1
        resp = agent_client.get(UPDATES_URL)
        assert resp.status_code == 200
        for u in resp.json()["results"]:
            assert u["agent"]["id"] == agent_user.pk

    def test_anon_cannot_list_updates(self, anon_client):
        resp = anon_client.get(UPDATES_URL)
        assert resp.status_code == 401

    def test_updates_are_read_only(self, admin_client, field_assigned, agent_user):
        resp = admin_client.post(
            UPDATES_URL,
            {"field": field_assigned.pk, "agent": agent_user.pk, "stage": "growing"},
            format="json",
        )
        assert resp.status_code == 405  # Method Not Allowed


@pytest.mark.django_db
class TestFieldUpdateRetrieve:
    def test_admin_can_retrieve_any_update(
        self, admin_client, field_assigned, agent_user
    ):
        update = _create_update(field_assigned, agent_user)
        resp = admin_client.get(update_url(update.pk))
        assert resp.status_code == 200
        assert resp.json()["id"] == update.pk

    def test_agent_can_retrieve_own_update(
        self, agent_client, field_assigned, agent_user
    ):
        update = _create_update(field_assigned, agent_user)
        resp = agent_client.get(update_url(update.pk))
        assert resp.status_code == 200

    def test_agent_cannot_retrieve_other_agents_update(
        self, another_agent_client, field_assigned, agent_user
    ):
        update = _create_update(field_assigned, agent_user)
        resp = another_agent_client.get(update_url(update.pk))
        assert resp.status_code == 404
