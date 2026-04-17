from rest_framework import serializers

from apps.accounts.serializers import UserSerializer
from apps.fields.serializers import FieldSerializer

from .models import FieldUpdate


class FieldUpdateSerializer(serializers.ModelSerializer):
    agent = UserSerializer(read_only=True)
    field = FieldSerializer(read_only=True)

    class Meta:
        model = FieldUpdate
        fields = ["id", "field", "agent", "stage", "notes", "created_at"]
        read_only_fields = fields
