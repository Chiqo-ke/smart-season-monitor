from datetime import date, timedelta

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsAdminRole
from apps.accounts.serializers import UserSerializer
from apps.fields.models import Field
from apps.updates.models import FieldUpdate
from apps.updates.serializers import FieldUpdateSerializer


def _status_breakdown(fields):
    breakdown = {}
    for f in fields:
        s = f.status
        breakdown[s] = breakdown.get(s, 0) + 1
    return breakdown


def _stage_breakdown(fields):
    breakdown = {}
    for f in fields:
        breakdown[f.stage] = breakdown.get(f.stage, 0) + 1
    return breakdown


class DashboardView(APIView):
    """GET /api/v1/dashboard/"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        if user.is_admin:
            return self._admin_response(request)
        return self._agent_response(request, user)

    def _admin_response(self, request):
        fields = list(
            Field.objects.select_related("assigned_to", "created_by")
            .prefetch_related("updates")
            .all()
        )
        today = date.today()
        fields_updated_today = FieldUpdate.objects.filter(
            created_at__date=today
        ).values("field_id").distinct().count()

        recent_updates = FieldUpdate.objects.select_related("field", "agent").order_by("-created_at")[:10]

        return Response(
            {
                "role": "admin",
                "summary": {
                    "total_fields": len(fields),
                    "total_agents": User.objects.filter(role="agent").count(),
                    "status_breakdown": _status_breakdown(fields),
                    "stage_breakdown": _stage_breakdown(fields),
                    "unassigned_fields": sum(1 for f in fields if f.assigned_to is None),
                    "fields_updated_today": fields_updated_today,
                },
                "recent_updates": FieldUpdateSerializer(
                    recent_updates, many=True, context={"request": request}
                ).data,
            }
        )

    def _agent_response(self, request, user):
        from apps.fields.serializers import FieldSerializer

        fields = list(
            Field.objects.filter(assigned_to=user)
            .select_related("assigned_to", "created_by")
            .prefetch_related("updates")
        )
        recent_updates = FieldUpdate.objects.filter(agent=user).select_related("field", "agent").order_by("-created_at")[:10]

        return Response(
            {
                "role": "agent",
                "summary": {
                    "total_assigned": len(fields),
                    "status_breakdown": _status_breakdown(fields),
                    "stage_breakdown": _stage_breakdown(fields),
                },
                "fields": FieldSerializer(fields, many=True, context={"request": request}).data,
                "recent_updates": FieldUpdateSerializer(
                    recent_updates, many=True, context={"request": request}
                ).data,
            }
        )


class AgentListView(APIView):
    """GET /api/v1/dashboard/agents/ — admin only"""

    permission_classes = [IsAdminRole]

    def get(self, request):
        agents = User.objects.filter(role="agent").order_by("email")
        return Response(UserSerializer(agents, many=True).data)
