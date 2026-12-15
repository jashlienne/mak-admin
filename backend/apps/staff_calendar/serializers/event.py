from rest_framework import serializers

from ..models import Event
from ..services.event_service import EventService


class EventSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    created_by_groups = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            "id", "title", "description", "event_type", "starts_at", "ends_at",
            "created_by_name", "created_by_groups", "can_edit",
        ]

    def get_created_by_name(self, event):
        return event.created_by.get_full_name() or event.created_by.get_username()

    def get_created_by_groups(self, event):
        return sorted(event.created_by.groups.values_list("name", flat=True))
    def get_can_edit(self, event):
        return event.can_be_changed_by(self.context["request"].user)

    def validate(self, attrs):
        starts = attrs.get("starts_at", getattr(self.instance, "starts_at", None))
        ends = attrs.get("ends_at", getattr(self.instance, "ends_at", None))
        if starts and ends and ends < starts:
            raise serializers.ValidationError({"ends_at": "End must be after the start."})
        return attrs

    def create(self, validated_data):
        return EventService(self.context["request"].user).create(validated_data)

    def update(self, instance, validated_data):
        return EventService(self.context["request"].user).update(instance, validated_data)
