from django.conf import settings
from django.db import models


class Stage(models.TextChoices):
    PLANTED = "planted", "Planted"
    GROWING = "growing", "Growing"
    READY = "ready", "Ready"
    HARVESTED = "harvested", "Harvested"


class Field(models.Model):
    name = models.CharField(max_length=255)
    crop_type = models.CharField(max_length=100)
    planting_date = models.DateField()
    stage = models.CharField(
        max_length=20,
        choices=Stage.choices,
        default=Stage.PLANTED,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_fields",
        limit_choices_to={"role": "agent"},
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_fields",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "fields_field"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.crop_type})"

    @property
    def status(self):
        from .services import FieldStatusService

        return FieldStatusService.compute_status(self)
