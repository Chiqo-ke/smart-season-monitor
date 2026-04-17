import pytest


USERS_URL = "/api/v1/users/"
ME_URL = "/api/v1/users/me/"


@pytest.mark.django_db
class TestUserCRUD:
    def test_admin_can_list_users(self, admin_client, admin_user, agent_user):
        resp = admin_client.get(USERS_URL)
        assert resp.status_code == 200
        emails = [u["email"] for u in resp.json()["results"]]
        assert "admin@smartseason.com" in emails

    def test_agent_cannot_list_users(self, agent_client):
        resp = agent_client.get(USERS_URL)
        assert resp.status_code == 403

    def test_anon_cannot_list_users(self, anon_client):
        resp = anon_client.get(USERS_URL)
        assert resp.status_code == 401

    def test_admin_can_create_user(self, admin_client):
        resp = admin_client.post(
            USERS_URL,
            {
                "username": "newagent",
                "email": "new@test.com",
                "password": "New@1234",
                "role": "agent",
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.json()["email"] == "new@test.com"

    def test_admin_can_retrieve_user(self, admin_client, agent_user):
        resp = admin_client.get(f"{USERS_URL}{agent_user.pk}/")
        assert resp.status_code == 200
        assert resp.json()["email"] == agent_user.email

    def test_admin_can_update_user(self, admin_client, agent_user):
        resp = admin_client.patch(
            f"{USERS_URL}{agent_user.pk}/",
            {"first_name": "Updated"},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.json()["first_name"] == "Updated"

    def test_admin_can_delete_user(self, admin_client, another_agent):
        resp = admin_client.delete(f"{USERS_URL}{another_agent.pk}/")
        assert resp.status_code == 204


@pytest.mark.django_db
class TestMeEndpoint:
    def test_admin_can_access_me(self, admin_client, admin_user):
        resp = admin_client.get(ME_URL)
        assert resp.status_code == 200
        assert resp.json()["email"] == admin_user.email

    def test_agent_can_access_me(self, agent_client, agent_user):
        resp = agent_client.get(ME_URL)
        assert resp.status_code == 200
        assert resp.json()["email"] == agent_user.email

    def test_anon_cannot_access_me(self, anon_client):
        resp = anon_client.get(ME_URL)
        assert resp.status_code == 401
