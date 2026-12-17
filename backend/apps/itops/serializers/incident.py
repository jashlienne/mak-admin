from rest_framework import serializers

from ..models import Asset, Incident
from ..services import person_name


class IncidentSerializer(serializers.ModelSerializer):
    asset_tag = serializers.CharField(source="asset.tag", read_only=True)
    asset_type = serializers.CharField(source="asset.type", read_only=True)
    holder_name = serializers.SerializerMethodField()
    replaced_by_tag = serializers.CharField(source="replaced_by.tag", read_only=True, default=None)

    class Meta:
        model = Incident
        fields = "__all__"

    def get_holder_name(self, obj):
        return person_name(obj.holder)


class ReportInput(serializers.Serializer):
    asset = serializers.PrimaryKeyRelatedField(queryset=Asset.objects.all())
    broken_on = serializers.DateField()
    reason = serializers.CharField()


class ResolveInput(serializers.Serializer):
    resolved_on = serializers.DateField(required=False)
    resolution = serializers.CharField(required=False, allow_blank=True, default="")


class ReplaceInput(ResolveInput):
    replacement = serializers.PrimaryKeyRelatedField(queryset=Asset.objects.all())
