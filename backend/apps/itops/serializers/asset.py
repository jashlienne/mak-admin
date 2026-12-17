from rest_framework import serializers

from ..models import Asset
from ..services import person_name


class AssetSerializer(serializers.ModelSerializer):
    holder_name = serializers.SerializerMethodField()
    open_incident = serializers.SerializerMethodField()

    class Meta:
        model = Asset
        fields = "__all__"
        read_only_fields = ["status", "assigned_to", "issued_on"]  # changed via the desk only

    def get_holder_name(self, obj):
        return person_name(obj.assigned_to)

    def get_open_incident(self, obj):
        rows = getattr(obj, "open_incidents", None)
        if rows is None:
            rows = list(obj.incidents.filter(resolved_on__isnull=True))
        return rows[0].id if rows else None
