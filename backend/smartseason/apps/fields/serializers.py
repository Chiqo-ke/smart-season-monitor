from rest_framework import serializers

from apps.accounts.serializers import UserSerializer

from .models import Field, FieldReport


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
    last_report_at = serializers.SerializerMethodField()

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
            "last_report_at",
        ]
        read_only_fields = ["id", "stage", "status", "created_by", "created_at", "updated_at", "last_report_at"]

    def get_status(self, obj):
        return obj.status

    def get_last_report_at(self, obj):
        latest = obj.reports.order_by("-created_at").first()
        return latest.created_at.isoformat() if latest else None

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)


class FieldUpdateStageSerializer(serializers.Serializer):
    stage = serializers.ChoiceField(choices=["growing", "ready", "harvested"])
    notes = serializers.CharField(required=False, default="", allow_blank=True)


class AssignFieldSerializer(serializers.Serializer):
    agent_id = serializers.IntegerField()


class SubmitReportSerializer(serializers.Serializer):
    rating = serializers.ChoiceField(choices=["good", "needs_attention", "critical"])
    notes = serializers.CharField(required=False, default="", allow_blank=True)


class FieldReportSerializer(serializers.ModelSerializer):
    agent = UserSerializer(read_only=True)

    class Meta:
        model = FieldReport
        fields = ["id", "field_id", "agent", "rating", "notes", "created_at"]
        read_only_fields = ["id", "field_id", "agent", "created_at"]
