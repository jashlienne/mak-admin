import openpyxl
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from itops.models import Asset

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
    help = "One-time import of the employee asset spreadsheet."

    def add_arguments(self, parser):
        parser.add_argument("path")
        parser.add_argument("--dry-run", action="store_true")

    @transaction.atomic
    def handle(self, path, dry_run, **options):
        book = openpyxl.load_workbook(path, data_only=True)

        # Returned first, so a re-issued item ends up with its current holder
        for r in rows(book[RETURNED]):
            returned = r["Date Returned"]
            note = (f"Returned by {text(r['Employee Name'])}"
                    f"{f' on {returned:%Y-%m-%d}' if returned else ''}, "
                    f"condition: {text(r['Condition']) or 'not recorded'}.")
            self.save(r["Laptop / Asset ID"], "laptop", "Laptop", None, None, note)
            self.save(self.card(r["Access Card"]), "other", "Access card", None, None, note)

        for r in rows(book[CURRENT]):
            user = self.user_for(r["Employee Name"], r["Email Address"])
            issued = r["Date Issued"]
            extras = (f"Charger: {clean_id(r['Laptop Charger / Asset Serial No.'])}. "
                      f"Also issued: {text(r['Other Company-Issued Equipment'])}.")
            self.save(r["Laptop / Asset ID"], "laptop", "Laptop", user, issued, extras)
            self.save(self.card(r["Access Card"]), "other", "Access card", user, issued, "")
            if not text(r["Access Card"]):
                self.stdout.write(self.style.WARNING(f"No access card: {text(r['Employee Name'])}"))

        if dry_run:
            transaction.set_rollback(True)
            self.stdout.write("Dry run, nothing saved.")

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

    def save(self, tag, kind, name, user, issued, note):
        tag = clean_id(tag)
        if not tag:
            return
        asset = Asset.objects.filter(tag__iexact=tag).first() or Asset(tag=tag)
        asset.type, asset.name = kind, name
        asset.assigned_to, asset.issued_on = user, issued
        asset.status = "assigned" if user else "in_stock"
        if note and note not in asset.notes:
            asset.notes = f"{asset.notes}\n{note}".strip()
        asset.save()
        self.stdout.write(f"{tag}: {user.email if user else 'in stock'}")
