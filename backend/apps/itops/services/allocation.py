from datetime import date

from django.db import transaction

from ..exceptions import DomainError
from ..models import Allocation, Asset
from .people import person_name


class AllocationService:
    """Who has what. The only code allowed to change Asset.assigned_to."""

    @transaction.atomic
    def issue(self, asset, user, on=None, reason=Allocation.IssueReason.NEW_HIRE, notes=""):
        if asset.status != Asset.Status.IN_STOCK:
            raise DomainError(f"{asset.tag} can't be issued: it is {asset.get_status_display().lower()}.")
        if not user.is_active:
            raise DomainError(f"{person_name(user)} is not an active user.")
        on = on or date.today()
        allocation = Allocation.objects.create(
            asset=asset, user=user, issued_on=on, issue_reason=reason, notes=notes)
        asset.move_to(Asset.Status.ASSIGNED)
        asset.assigned_to, asset.issued_on = user, on
        asset.save()
        return allocation

    @transaction.atomic
    def return_asset(self, asset, on=None, reason=Allocation.ReturnReason.OTHER,
                     condition=Allocation.Condition.GOOD):
        allocation = asset.allocations.select_for_update().filter(returned_on__isnull=True).first()
        if not allocation:
            raise DomainError(f"{asset.tag} isn't with anyone.")
        if condition == Allocation.Condition.DAMAGED and asset.status == Asset.Status.ASSIGNED:
            raise DomainError("Report the breakage before returning a damaged asset.")
        allocation.close(on or date.today(), reason, condition)
        allocation.save()
        asset.assigned_to = asset.issued_on = None
        if asset.status == Asset.Status.ASSIGNED:
            asset.move_to(Asset.Status.IN_STOCK)
        asset.save()
        return allocation
