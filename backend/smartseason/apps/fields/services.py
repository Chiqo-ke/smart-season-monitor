from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Field, Stage

REPORT_OVERDUE_DAYS = 14


class FieldStatusService:
    """Computes the derived status for a Field instance (never stored in DB)."""

    @staticmethod
    def compute_status(field: Field) -> str:
        if field.stage == Stage.HARVESTED:
            return "completed"

        if field.assigned_to is None:
            return "at_risk"

        today = date.today()
        days_since_planting = (today - field.planting_date).days

        if field.stage == Stage.PLANTED and days_since_planting > 21:
            return "at_risk"

        if field.stage == Stage.GROWING and days_since_planting > 90:
            return "at_risk"

        if field.stage == Stage.READY:
            latest_update = field.updates.order_by("-created_at").first()
            if latest_update is None:
                return "at_risk"
            days_since_update = (today - latest_update.created_at.date()).days
            if days_since_update > 7:
                return "at_risk"

        # No update in 14 days from planting
        latest_update = field.updates.order_by("-created_at").first()
        if latest_update is None and days_since_planting > 14:
            return "at_risk"

        # No condition report in 14 days → at_risk
        latest_report = field.reports.order_by("-created_at").first()
        if latest_report is None and days_since_planting > REPORT_OVERDUE_DAYS:
            return "at_risk"
        if latest_report is not None:
            days_since_report = (today - latest_report.created_at.date()).days
            if days_since_report > REPORT_OVERDUE_DAYS:
                return "at_risk"

        return "active"


VALID_TRANSITIONS = {
    Stage.PLANTED: [Stage.GROWING],
    Stage.GROWING: [Stage.READY],
    Stage.READY: [Stage.HARVESTED],
    Stage.HARVESTED: [],
}


class StageTransitionService:
    """Handles validated, atomic stage transitions and FieldUpdate creation."""

    @staticmethod
    def apply_update(field: Field, agent, new_stage: str, notes: str = "") -> "FieldUpdate":  # noqa: F821
        from apps.updates.models import FieldUpdate

        allowed = VALID_TRANSITIONS.get(field.stage, [])
        if new_stage not in allowed:
            raise ValidationError(
                f"Cannot transition from '{field.stage}' to '{new_stage}'. "
                f"Allowed next stages: {allowed or 'none (already harvested)'}."
            )

        with transaction.atomic():
            field.stage = new_stage
            field.save(update_fields=["stage", "updated_at"])
            update = FieldUpdate.objects.create(
                field=field,
                agent=agent,
                stage=new_stage,
                notes=notes,
            )

        return update
