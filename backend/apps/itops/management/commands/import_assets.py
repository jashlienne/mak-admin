import openpyxl
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.itops.exceptions import DomainError
from apps.itops.models import Allocation, Asset
from apps.itops.services import AssetDesk

CURRENT = "Staff & Asset Details"
RETURNED = "Asset Checklist Returned"


def text(value):
    return str(value or "").strip()


def clean_id(value):
    return "".join(text(value).split())  # "LAPT - 26H69G3" -> "LAPT-26H69G3"


def rows(sheet):
    """Yield filled rows as dicts keyed by the header row (row 4)."""
    values = sheet.iter_rows(min_row=4, values_only=True)
    header = [text(h) for h in next(values)]
    for row in values:
        data = dict(zip(header, row))
        if text(data.get("Employee Name")):
            yield data


class Command(BaseCommand):
    help = "One-time import of the employee asset spreadsheet. Holders go through the desk, so history is recorded."

    def add_arguments(self, parser):
        parser.add_argument("path")
        parser.add_argument("--dry-run", action="store_true")

    @transaction.atomic
    def handle(self, path, dry_run, **options):
        self.desk = AssetDesk()
        book = openpyxl.load_workbook(path, data_only=True)

        # Returned first, so a re-issued item ends up with its current holder
        for r in rows(book[RETURNED]):
            returned = r["Date Returned"]
            note = (f"Returned by {text(r['Employee Name'])}"
                    f"{f' on {returned:%Y-%m-%d}' if returned else ''}, "
                    f"condition: {text(r['Condition']) or 'not recorded'}.")
            laptop = r["Laptop / Asset ID"]
            self.place(laptop, "laptop", "Laptop", note=note)
            self.place(self.charger_tag(laptop), "charger", "Laptop charger", note=note,
                       serial=r["Laptop Charger / Asset Serial No."])
            self.place(self.card(r["Access Card"]), "access_card", "Access card", note=note)

        for r in rows(book[CURRENT]):
            user = self.user_for(r["Employee Name"], r["Email Address"])
            issued = r["Date Issued"].date() if r["Date Issued"] else None
            laptop = r["Laptop / Asset ID"]
            extras = f"Also issued: {text(r['Other Company-Issued Equipment'])}."
            self.place(laptop, "laptop", "Laptop", user, issued, extras)
            self.place(self.charger_tag(laptop), "charger", "Laptop charger", user, issued,
                       serial=r["Laptop Charger / Asset Serial No."])
            self.place(self.card(r["Access Card"]), "access_card", "Access card", user, issued)
            if not text(r["Access Card"]):
                self.stdout.write(self.style.WARNING(f"No access card: {text(r['Employee Name'])}"))

        if dry_run:
            transaction.set_rollback(True)
            self.stdout.write("Dry run, nothing saved.")

    def charger_tag(self, laptop_id):
        # The sheet's charger "serial" is the same for everyone, so tag by laptop
        return f"CHG-{clean_id(laptop_id)}" if clean_id(laptop_id) else ""

    def card(self, value):
        return f"CARD-{clean_id(value)}" if clean_id(value) else ""

    def user_for(self, name, email):
        User = get_user_model()
        email = text(email).lower()
        user = (User.objects.filter(email__iexact=email).first()
                or User.objects.filter(username__iexact=email).first())
        if not user:
            # No password: they can't log in until one is set
            user = User(**{User.USERNAME_FIELD: email})
            user.email = email
            user.first_name = text(name)[:150]
            user.set_unusable_password()
            user.save()
            self.stdout.write(f"New user: {email}")
        return user

    def place(self, tag, kind, name, user=None, issued=None, note="", serial=""):
        tag = clean_id(tag)
        if not tag:
            return
        asset = Asset.objects.filter(tag__iexact=tag).first() or Asset(tag=tag)
        asset.type, asset.name, asset.serial_number = kind, name, clean_id(serial)
        if note and note not in asset.notes:
            asset.notes = f"{asset.notes}\n{note}".strip()
        asset.save()
        if user and asset.assigned_to_id != user.id:
            try:
                if asset.is_held:
                    self.desk.return_asset(asset, reason=Allocation.ReturnReason.TRANSFER)
                self.desk.issue(asset, user, issued)
            except DomainError as e:
                self.stdout.write(self.style.WARNING(f"{tag}: {e}"))
        self.stdout.write(f"{tag}: {asset.assigned_to.email if asset.assigned_to_id else 'in stock'}")
