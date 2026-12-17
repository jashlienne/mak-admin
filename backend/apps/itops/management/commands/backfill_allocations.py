from datetime import date

from django.core.management.base import BaseCommand

from apps.itops.models import Allocation, Asset


class Command(BaseCommand):
    help = "Create allocation history for assets that already have a holder (run once after upgrading)."

    def handle(self, **options):
        made = 0
        for asset in Asset.objects.filter(assigned_to__isnull=False):
            if not asset.allocations.filter(returned_on__isnull=True).exists():
                Allocation.objects.create(asset=asset, user=asset.assigned_to,
                                          issued_on=asset.issued_on or date.today())
                made += 1
        self.stdout.write(f"{made} allocation(s) created.")
