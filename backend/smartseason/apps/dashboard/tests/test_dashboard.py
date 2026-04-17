import pytest


DASHBOARD_URL = "/api/v1/dashboard/"
AGENTS_URL = "/api/v1/dashboard/agents/"


@pytest.mark.django_db
class TestAdminDashboard:
    def test_admin_gets_dashboard(self, admin_client, field_assigned, field_unassigned):
        resp = admin_client.get(DASHBOARD_URL)
        assert resp.status_code == 200
        data = resp.json()
        assert data["role"] == "admin"
        summary = data["summary"]
        assert "total_fields" in summary
        assert "total_agents" in summary
        assert "status_breakdown" in summary
        assert "stage_breakdown" in summary
        assert "unassigned_fields" in summary
        assert "fields_updated_today" in summary
        assert "recent_updates" in data
        assert summary["total_fields"] == 2

    def test_admin_dashboard_unassigned_count(
        self, admin_client, field_assigned, field_unassigned
    ):
        resp = admin_client.get(DASHBOARD_URL)
        assert resp.json()["summary"]["unassigned_fields"] == 1


@pytest.mark.django_db
class TestAgentDashboard:
    def test_agent_gets_dashboard(self, agent_client, field_assigned, field_unassigned):
        resp = agent_client.get(DASHBOARD_URL)
        assert resp.status_code == 200
        data = resp.json()
        assert data["role"] == "agent"
        summary = data["summary"]
        assert "total_assigned" in summary
        assert "status_breakdown" in summary
        assert "stage_breakdown" in summary
        assert "fields" in data
        assert "recent_updates" in data
        # agent only sees their assigned fields
        assert summary["total_assigned"] == 1

    def test_anon_cannot_access_dashboard(self, anon_client):
        resp = anon_client.get(DASHBOARD_URL)
        assert resp.status_code == 401


@pytest.mark.django_db
class TestAgentListView:
    def test_admin_can_list_agents(self, admin_client, agent_user, another_agent):
        resp = admin_client.get(AGENTS_URL)
        assert resp.status_code == 200
        agents_data = resp.json()
        assert isinstance(agents_data, list)
        emails = [a["email"] for a in agents_data]
        assert agent_user.email in emails
        assert another_agent.email in emails

    def test_agent_cannot_access_agents_list(self, agent_client):
        resp = agent_client.get(AGENTS_URL)
        assert resp.status_code == 403

    def test_anon_cannot_access_agents_list(self, anon_client):
        resp = anon_client.get(AGENTS_URL)
        assert resp.status_code == 401
