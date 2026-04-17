from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from .models import FieldUpdate
from .serializers import FieldUpdateSerializer


class FieldUpdateViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    Read-only. Updates are created exclusively via POST /fields/{id}/update-stage/.

    GET /api/v1/updates/      — admin: all, agent: own updates
    GET /api/v1/updates/{id}/ — retrieve single update
    """

    serializer_class = FieldUpdateSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = FieldUpdate.objects.select_related("field", "agent")
        if user.is_admin:
            return qs.all()
        return qs.filter(agent=user)
