from django.conf import settings
from django.db import models

from apps.fields.models import Stage


class FieldUpdate(models.Model):
    field = models.ForeignKey(
        "fields.Field",
        on_delete=models.CASCADE,
        related_name="updates",
    )
    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="field_updates",
    )
    stage = models.CharField(max_length=20, choices=Stage.choices)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "updates_fieldupdate"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Update({self.field_id}, {self.stage}, {self.created_at:%Y-%m-%d})"
