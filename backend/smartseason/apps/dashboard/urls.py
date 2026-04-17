from django.urls import path

from .views import AgentListView, DashboardView

urlpatterns = [
    path("", DashboardView.as_view(), name="dashboard"),
    path("agents/", AgentListView.as_view(), name="dashboard-agents"),
]
