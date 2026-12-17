from django.contrib.auth import get_user_model
from rest_framework import serializers

from ..models import Allocation
from ..services import person_name

User = get_user_model()


class AllocationSerializer(serializers.ModelSerializer):
    asset_tag = serializers.CharField(source="asset.tag", read_only=True)
    asset_name = serializers.CharField(source="asset.name", read_only=True)
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = Allocation
        fields = "__all__"

    def get_user_name(self, obj):
        return person_name(obj.user)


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


class OffboardInput(serializers.Serializer):
    returns = serializers.DictField(child=serializers.ChoiceField(Allocation.Condition.choices))
    returned_on = serializers.DateField(required=False)
    deactivate = serializers.BooleanField(default=False)
