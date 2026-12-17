from django.conf import settings
from django.db import models

from ..exceptions import DomainError
from .asset import Asset


class Incident(models.Model):
    """A breakage. holder = who had the asset when it broke."""

    class Outcome(models.TextChoices):
        REPAIRED = "repaired", "Repaired"
        REPLACED = "replaced", "Replaced"
        WRITTEN_OFF = "written_off", "Written off"

    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="incidents")
    holder = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                               on_delete=models.SET_NULL, related_name="it_incidents")
    broken_on = models.DateField()
    reason = models.TextField()
    resolved_on = models.DateField(null=True, blank=True)
    outcome = models.CharField(max_length=15, choices=Outcome.choices, blank=True)
    resolution = models.TextField(blank=True)
    replaced_by = models.ForeignKey(Asset, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="replaces")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-broken_on", "-id"]

    def __str__(self):
        return f"{self.asset.tag} broke on {self.broken_on}"

    @property
    def is_open(self):
        return self.resolved_on is None

    def close(self, on, outcome, note="", replaced_by=None):
        if not self.is_open:
            raise DomainError("This breakage is already closed.")
        if on < self.broken_on:
            raise DomainError("Resolved date can't be before the date it broke.")
        self.resolved_on, self.outcome, self.resolution = on, outcome, note
        self.replaced_by = replaced_by
