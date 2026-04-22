from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import User
from apps.accounts.permissions import IsAdminRole

from .models import Field, FieldReport
from .serializers import (
    AssignFieldSerializer,
    FieldReportSerializer,
    FieldSerializer,
    FieldUpdateStageSerializer,
    SubmitReportSerializer,
)
from .services import StageTransitionService


class FieldViewSet(viewsets.ModelViewSet):
    """
    GET    /api/v1/fields/                   — list fields (admin: all, agent: assigned only)
    POST   /api/v1/fields/                   — create field (admin only)
    GET    /api/v1/fields/{id}/              — retrieve
    PATCH  /api/v1/fields/{id}/              — update (admin only)
    DELETE /api/v1/fields/{id}/              — delete (admin only)
    POST   /api/v1/fields/{id}/assign/       — assign agent (admin only)
    POST   /api/v1/fields/{id}/update-stage/ — advance stage (agent, own field)
    """

    serializer_class = FieldSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        qs = Field.objects.select_related("assigned_to", "created_by").prefetch_related("updates", "reports")
        if user.is_admin:
            return qs.all()
        return qs.filter(assigned_to=user)

    def get_permissions(self):
        if self.action in ("create", "partial_update", "destroy", "assign"):
            return [IsAdminRole()]
        return [IsAuthenticated()]

    @action(detail=True, methods=["post"], permission_classes=[IsAdminRole])
    def assign(self, request, pk=None):
        field = self.get_object()
        serializer = AssignFieldSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        agent_id = serializer.validated_data["agent_id"]
        try:
            agent = User.objects.get(pk=agent_id, role="agent")
        except User.DoesNotExist:
            return Response(
                {"detail": f"No agent found with id={agent_id}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        field.assigned_to = agent
        field.save(update_fields=["assigned_to", "updated_at"])
        return Response(FieldSerializer(field, context={"request": request}).data)

    @action(detail=True, methods=["post"], url_path="update-stage", permission_classes=[IsAuthenticated])
    def update_stage(self, request, pk=None):
        field = self.get_object()

        # Agents can only update their own assigned fields
        if request.user.is_agent and field.assigned_to != request.user:
            return Response(
                {"detail": "You can only update stages for your assigned fields."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = FieldUpdateStageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            update = StageTransitionService.apply_update(
                field=field,
                agent=request.user,
                new_stage=serializer.validated_data["stage"],
                notes=serializer.validated_data.get("notes", ""),
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.message})

        from apps.updates.serializers import FieldUpdateSerializer

        return Response(
            FieldUpdateSerializer(update, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="submit-report", permission_classes=[IsAuthenticated])
    def submit_report(self, request, pk=None):
        field = self.get_object()

        # Agents can only report on their own assigned fields
        if request.user.is_agent and field.assigned_to != request.user:
            return Response(
                {"detail": "You can only submit reports for your assigned fields."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = SubmitReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        report = FieldReport.objects.create(
            field=field,
            agent=request.user,
            rating=serializer.validated_data["rating"],
            notes=serializer.validated_data.get("notes", ""),
        )

        return Response(
            FieldReportSerializer(report, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )
