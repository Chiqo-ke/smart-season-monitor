import datetime

import pytest


FIELDS_URL = "/api/v1/fields/"


def field_url(pk):
    return f"{FIELDS_URL}{pk}/"


def assign_url(pk):
    return f"{FIELDS_URL}{pk}/assign/"


def update_stage_url(pk):
    return f"{FIELDS_URL}{pk}/update-stage/"


@pytest.mark.django_db
class TestFieldList:
    def test_admin_sees_all_fields(self, admin_client, field_assigned, field_unassigned):
        resp = admin_client.get(FIELDS_URL)
        assert resp.status_code == 200
        assert resp.json()["count"] == 2

    def test_agent_sees_only_assigned_fields(
        self, agent_client, field_assigned, field_unassigned
    ):
        resp = agent_client.get(FIELDS_URL)
        assert resp.status_code == 200
        ids = [f["id"] for f in resp.json()["results"]]
        assert field_assigned.pk in ids
        assert field_unassigned.pk not in ids

    def test_anon_cannot_list_fields(self, anon_client):
        resp = anon_client.get(FIELDS_URL)
        assert resp.status_code == 401


@pytest.mark.django_db
class TestFieldCreate:
    def test_admin_can_create_field(self, admin_client, agent_user):
        resp = admin_client.post(
            FIELDS_URL,
            {
                "name": "New Plot",
                "crop_type": "Cassava",
                "planting_date": str(datetime.date.today()),
                "assigned_to_id": agent_user.pk,
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.json()["name"] == "New Plot"

    def test_agent_cannot_create_field(self, agent_client, agent_user):
        resp = agent_client.post(
            FIELDS_URL,
            {
                "name": "Agent Plot",
                "crop_type": "Rice",
                "planting_date": str(datetime.date.today()),
            },
            format="json",
        )
        assert resp.status_code == 403


@pytest.mark.django_db
class TestFieldRetrieve:
    def test_admin_can_retrieve_any_field(self, admin_client, field_unassigned):
        resp = admin_client.get(field_url(field_unassigned.pk))
        assert resp.status_code == 200

    def test_agent_can_retrieve_assigned_field(self, agent_client, field_assigned):
        resp = agent_client.get(field_url(field_assigned.pk))
        assert resp.status_code == 200

    def test_agent_cannot_retrieve_unassigned_field(
        self, agent_client, field_unassigned
    ):
        resp = agent_client.get(field_url(field_unassigned.pk))
        assert resp.status_code == 404


@pytest.mark.django_db
class TestFieldAssign:
    def test_admin_can_assign_field(self, admin_client, field_unassigned, agent_user):
        resp = admin_client.post(
            assign_url(field_unassigned.pk),
            {"agent_id": agent_user.pk},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.json()["assigned_to"]["id"] == agent_user.pk

    def test_agent_cannot_assign_field(self, agent_client, field_assigned, another_agent):
        resp = agent_client.post(
            assign_url(field_assigned.pk),
            {"agent_id": another_agent.pk},
            format="json",
        )
        assert resp.status_code == 403


@pytest.mark.django_db
class TestFieldUpdateStage:
    def test_agent_can_update_stage(self, agent_client, field_assigned):
        resp = agent_client.post(
            update_stage_url(field_assigned.pk),
            {"stage": "growing", "notes": "Looking good"},
            format="json",
        )
        assert resp.status_code == 201
        assert resp.json()["stage"] == "growing"

    def test_invalid_stage_transition_rejected(self, agent_client, field_assigned):
        # planted → harvested is invalid (must go through growing and ready)
        resp = agent_client.post(
            update_stage_url(field_assigned.pk),
            {"stage": "harvested", "notes": "Skip"},
            format="json",
        )
        assert resp.status_code == 400

    def test_agent_cannot_update_unassigned_field(
        self, agent_client, field_unassigned
    ):
        resp = agent_client.post(
            update_stage_url(field_unassigned.pk),
            {"stage": "growing", "notes": ""},
            format="json",
        )
        assert resp.status_code == 404

    def test_admin_can_update_any_field_stage(self, admin_client, field_assigned):
        resp = admin_client.post(
            update_stage_url(field_assigned.pk),
            {"stage": "growing", "notes": "Admin update"},
            format="json",
        )
        assert resp.status_code == 201
