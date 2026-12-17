from django.conf import settings
from django.db import models

from ..exceptions import InvalidTransition


class Asset(models.Model):
    class Type(models.TextChoices):
        LAPTOP = "laptop", "Laptop"
        DESKTOP = "desktop", "Desktop"
        MONITOR = "monitor", "Monitor"
        PHONE = "phone", "Phone"
        CHARGER = "charger", "Charger"
        ACCESS_CARD = "access_card", "Access card"
        PERIPHERAL = "peripheral", "Peripheral"
        SOFTWARE = "software", "Software licence"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        IN_STOCK = "in_stock", "In stock"
        ASSIGNED = "assigned", "Assigned"
        BROKEN = "broken", "Broken"
        REPAIR = "repair", "In repair"
        RETIRED = "retired", "Retired"

    # The only moves an asset may make. Retired is final.
    TRANSITIONS = {
        "in_stock": {"assigned", "broken", "retired"},
        "assigned": {"in_stock", "broken"},          # in_stock = handed back
        "broken": {"repair", "assigned", "in_stock", "retired"},
        "repair": {"broken", "assigned", "in_stock", "retired"},
        "retired": set(),
    }

    tag = models.CharField(max_length=30, unique=True)  # e.g. LAPT-26H69G3
    name = models.CharField(max_length=120)
    type = models.CharField(max_length=20, choices=Type.choices)
    serial_number = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_STOCK)
    # Current holder. Only AllocationService changes this; history lives in Allocation.
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="it_assets",
    )
    issued_on = models.DateField(null=True, blank=True)
    purchased_on = models.DateField(null=True, blank=True)
    warranty_until = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["tag"]

    def __str__(self):
        return f"{self.tag} - {self.name}"

    @property
    def is_held(self):
        return self.assigned_to_id is not None

    def move_to(self, status):
        if status == self.status:
            return
        if status not in self.TRANSITIONS[self.status]:
            raise InvalidTransition(
                f"{self.tag} can't go from {self.get_status_display()} "
                f"to {self.Status(status).label}.")
        self.status = status

    def settled_status(self):
        """Where a working asset belongs: with its holder, or back in stock."""
        return self.Status.ASSIGNED if self.is_held else self.Status.IN_STOCK
