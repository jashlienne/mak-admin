from rest_framework import serializers

from ..models import ActivityLog


class ActivityLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = ActivityLog
        fields = ["id", "action", "event_title", "actor_name", "changed_fields", "created_at"]

    def get_actor_name(self, log):
        return log.actor.get_full_name() or log.actor.get_username()
