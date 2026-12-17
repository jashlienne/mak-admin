from rest_framework import serializers

from ..models import Ticket
from ..services import person_name


class TicketSerializer(serializers.ModelSerializer):
    reporter_name = serializers.SerializerMethodField()
    assignee_name = serializers.SerializerMethodField()
    asset_tag = serializers.CharField(source="asset.tag", read_only=True, default=None)

    class Meta:
        model = Ticket
        fields = "__all__"
        read_only_fields = ["reporter", "assignee", "status", "resolution", "resolved_at"]

    def get_reporter_name(self, obj):
        return person_name(obj.reporter)

    def get_assignee_name(self, obj):
        return person_name(obj.assignee)

    def validate_asset(self, asset):
        user = self.context["request"].user
        if asset and not user.is_staff and asset.assigned_to_id != user.id:
            raise serializers.ValidationError("That asset isn't assigned to you.")
        return asset


class NoteInput(serializers.Serializer):
    note = serializers.CharField(required=False, allow_blank=True, default="")
