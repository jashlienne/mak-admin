from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Allocation, Asset, HistoryEntry, Incident, Offboarding, Ticket
from .services import person_name

User = get_user_model()


class AssetSerializer(serializers.ModelSerializer):
    holder_name = serializers.SerializerMethodField()
    open_incident = serializers.SerializerMethodField()

    class Meta:
        model = Asset
        fields = "__all__"
        read_only_fields = ["status", "assigned_to", "issued_on", "retired_on", "retired_reason"]  # changed via the desk only

    def get_holder_name(self, obj):
        return person_name(obj.assigned_to)

    def get_open_incident(self, obj):
        rows = getattr(obj, "open_incidents", None)
        if rows is None:
            rows = list(obj.incidents.filter(resolved_on__isnull=True))
        return rows[0].id if rows else None


class AllocationSerializer(serializers.ModelSerializer):
    asset_tag = serializers.CharField(source="asset.tag", read_only=True)
    asset_name = serializers.CharField(source="asset.name", read_only=True)
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = Allocation
        fields = "__all__"

    def get_user_name(self, obj):
        return person_name(obj.user)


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


class OffboardingSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    reason_label = serializers.CharField(source="get_reason_display", read_only=True)

    class Meta:
        model = Offboarding
        fields = "__all__"

    def get_user_name(self, obj):
        return person_name(obj.user)


class HistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = HistoryEntry
        fields = ["id", "at", "actor_name", "category", "action", "summary",
                  "asset", "asset_tag", "person", "person_name", "details"]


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


# Inputs for the workflow endpoints (not tied to a model)
class IssueInput(serializers.Serializer):
    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.filter(is_active=True))
    issued_on = serializers.DateField(required=False)
    reason = serializers.ChoiceField(Allocation.IssueReason.choices,
                                     default=Allocation.IssueReason.NEW_HIRE)


class ReturnInput(serializers.Serializer):
    condition = serializers.ChoiceField(Allocation.Condition.choices,
                                        default=Allocation.Condition.GOOD)
    reason = serializers.ChoiceField(Allocation.ReturnReason.choices,
                                     default=Allocation.ReturnReason.OTHER)
    returned_on = serializers.DateField(required=False)
    note = serializers.CharField(required=False, allow_blank=True, default="")


class ReportInput(serializers.Serializer):
    asset = serializers.PrimaryKeyRelatedField(queryset=Asset.objects.all())
    broken_on = serializers.DateField()
    reason = serializers.CharField()


class ResolveInput(serializers.Serializer):
    resolved_on = serializers.DateField(required=False)
    resolution = serializers.CharField(required=False, allow_blank=True, default="")


class ReplaceInput(ResolveInput):
    replacement = serializers.PrimaryKeyRelatedField(queryset=Asset.objects.all())


class OffboardInput(serializers.Serializer):
    returns = serializers.DictField(child=serializers.ChoiceField(Allocation.Condition.choices))
    returned_on = serializers.DateField(required=False)
    deactivate = serializers.BooleanField(default=False)
    leaving_reason = serializers.ChoiceField(Offboarding.Reason.choices,
                                             default=Offboarding.Reason.OTHER)
    last_day = serializers.DateField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class RetireInput(serializers.Serializer):
    retired_on = serializers.DateField(required=False)
    reason = serializers.ChoiceField(Asset.RetireReason.choices, default=Asset.RetireReason.OTHER)
    note = serializers.CharField(required=False, allow_blank=True, default="")


# Corrections: every field optional, only what is sent is changed.
class AllocationEditInput(serializers.Serializer):
    issued_on = serializers.DateField(required=False)
    returned_on = serializers.DateField(required=False, allow_null=True)
    issue_reason = serializers.ChoiceField(Allocation.IssueReason.choices, required=False)
    return_reason = serializers.ChoiceField(Allocation.ReturnReason.choices, required=False)
    return_condition = serializers.ChoiceField(Allocation.Condition.choices, required=False)
    notes = serializers.CharField(required=False, allow_blank=True)


class IncidentEditInput(serializers.Serializer):
    broken_on = serializers.DateField(required=False)
    reason = serializers.CharField(required=False)
    resolved_on = serializers.DateField(required=False, allow_null=True)
    resolution = serializers.CharField(required=False, allow_blank=True)


class OffboardingEditInput(serializers.Serializer):
    reason = serializers.ChoiceField(Offboarding.Reason.choices, required=False)
    last_day = serializers.DateField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True)


class NoteInput(serializers.Serializer):
    note = serializers.CharField(required=False, allow_blank=True, default="")
