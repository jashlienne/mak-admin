from rest_framework import serializers

from .models import Asset, Ticket


class AssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Asset
        fields = "__all__"


class TicketSerializer(serializers.ModelSerializer):
    reporter_name = serializers.CharField(source="reporter.get_username", read_only=True)
    asset_tag = serializers.CharField(source="asset.tag", read_only=True, default=None)

    class Meta:
        model = Ticket
        fields = "__all__"
        read_only_fields = ["reporter"]

    def validate_asset(self, asset):
        user = self.context["request"].user
        if asset and not user.is_staff and asset.assigned_to_id != user.id:
            raise serializers.ValidationError("That asset isn't assigned to you.")
        return asset

    def validate(self, data):
        # Staff only fields: a normal user can't set these when raising a ticket
        if not self.context["request"].user.is_staff:
            data.pop("status", None)
            data.pop("resolution", None)
        return data
