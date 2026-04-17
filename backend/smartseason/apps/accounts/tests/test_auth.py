import pytest


LOGIN_URL = "/api/v1/auth/login/"
REFRESH_URL = "/api/v1/auth/token/refresh/"
LOGOUT_URL = "/api/v1/auth/logout/"


@pytest.mark.django_db
class TestLogin:
    def test_login_valid_credentials(self, agent_user, anon_client):
        resp = anon_client.post(
            LOGIN_URL,
            {"email": "agent1@smartseason.com", "password": "Agent@1234"},
            format="json",
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access" in data
        assert "refresh" in data
        assert data["user"]["email"] == "agent1@smartseason.com"

    def test_login_invalid_password(self, agent_user, anon_client):
        resp = anon_client.post(
            LOGIN_URL,
            {"email": "agent1@smartseason.com", "password": "wrongpassword"},
            format="json",
        )
        assert resp.status_code == 401

    def test_login_nonexistent_email(self, anon_client):
        resp = anon_client.post(
            LOGIN_URL,
            {"email": "nobody@example.com", "password": "whatever"},
            format="json",
        )
        assert resp.status_code == 401

    def test_login_missing_fields(self, anon_client):
        resp = anon_client.post(LOGIN_URL, {}, format="json")
        assert resp.status_code == 400


@pytest.mark.django_db
class TestTokenRefresh:
    def test_refresh_valid_token(self, agent_user, anon_client):
        login_resp = anon_client.post(
            LOGIN_URL,
            {"email": "agent1@smartseason.com", "password": "Agent@1234"},
            format="json",
        )
        refresh = login_resp.json()["refresh"]
        resp = anon_client.post(REFRESH_URL, {"refresh": refresh}, format="json")
        assert resp.status_code == 200
        assert "access" in resp.json()

    def test_refresh_invalid_token(self, anon_client):
        resp = anon_client.post(REFRESH_URL, {"refresh": "badtoken"}, format="json")
        assert resp.status_code == 401


@pytest.mark.django_db
class TestLogout:
    def test_logout_blacklists_token(self, agent_user, anon_client):
        login_resp = anon_client.post(
            LOGIN_URL,
            {"email": "agent1@smartseason.com", "password": "Agent@1234"},
            format="json",
        )
        data = login_resp.json()
        refresh = data["refresh"]
        access = data["access"]
        anon_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        resp = anon_client.post(LOGOUT_URL, {"refresh": refresh}, format="json")
        assert resp.status_code == 204
        # Token should now be blacklisted — refresh should fail
        resp2 = anon_client.post(REFRESH_URL, {"refresh": refresh}, format="json")
        assert resp2.status_code == 401

    def test_logout_unauthenticated(self, anon_client):
        resp = anon_client.post(LOGOUT_URL, {"refresh": "any"}, format="json")
        assert resp.status_code == 401
