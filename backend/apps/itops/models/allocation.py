from django.conf import settings
from django.db import models
from django.db.models import Q

from ..exceptions import DomainError
from .asset import Asset


class Allocation(models.Model):
    """One loan of an asset to a person, from issue to return."""

    class IssueReason(models.TextChoices):
        NEW_HIRE = "new_hire", "New hire"
        REPLACEMENT = "replacement", "Replacement"
        TRANSFER = "transfer", "Transfer"
        OTHER = "other", "Other"

    class ReturnReason(models.TextChoices):
        OFFBOARDING = "offboarding", "Offboarding"
        REPLACED = "replaced", "Replaced"
        TRANSFER = "transfer", "Transfer"
        OTHER = "other", "Other"

    class Condition(models.TextChoices):
        GOOD = "good", "Good"
        DAMAGED = "damaged", "Damaged"

    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="allocations")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                             related_name="it_allocations")
    issued_on = models.DateField()
    returned_on = models.DateField(null=True, blank=True)
    issue_reason = models.CharField(max_length=20, choices=IssueReason.choices,
                                    default=IssueReason.NEW_HIRE)
    return_reason = models.CharField(max_length=20, choices=ReturnReason.choices, blank=True)
    return_condition = models.CharField(max_length=10, choices=Condition.choices, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-issued_on", "-id"]
        constraints = [models.UniqueConstraint(
            fields=["asset"], condition=Q(returned_on__isnull=True),
            name="one_open_allocation_per_asset")]

    @property
    def is_open(self):
        return self.returned_on is None

    def close(self, on, reason, condition):
        if not self.is_open:
            raise DomainError("This allocation is already closed.")
        if on < self.issued_on:
            raise DomainError("Return date can't be before the issue date.")
        self.returned_on, self.return_reason, self.return_condition = on, reason, condition
