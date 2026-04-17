from rest_framework import serializers

from apps.accounts.serializers import UserSerializer

from .models import Field


class FieldSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    assigned_to = UserSerializer(read_only=True)
    assigned_to_id = serializers.PrimaryKeyRelatedField(
        source="assigned_to",
        queryset=__import__("apps.accounts.models", fromlist=["User"]).User.objects.filter(role="agent"),
        write_only=True,
        required=False,
        allow_null=True,
    )
    created_by = UserSerializer(read_only=True)

    class Meta:
        model = Field
        fields = [
            "id",
            "name",
            "crop_type",
            "planting_date",
            "stage",
            "status",
            "assigned_to",
            "assigned_to_id",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "stage", "status", "created_by", "created_at", "updated_at"]

    def get_status(self, obj):
        return obj.status

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)


class FieldUpdateStageSerializer(serializers.Serializer):
    stage = serializers.ChoiceField(choices=["growing", "ready", "harvested"])
    notes = serializers.CharField(required=False, default="", allow_blank=True)


class AssignFieldSerializer(serializers.Serializer):
    agent_id = serializers.IntegerField()
