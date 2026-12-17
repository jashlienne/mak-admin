from datetime import date

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .management.commands.import_assets import Command as ImportAssetsCommand
from .models import Asset, Incident, Ticket


class ItOpsApiTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.employee = user_model.objects.create_user(username="employee", password="test-pass")
        self.admin = user_model.objects.create_user(
            username="it-admin", password="test-pass", is_staff=True
        )
        self.asset = Asset.objects.create(
            tag="IT-LAP-001",
            name="Work laptop",
            type=Asset.Type.LAPTOP,
            assigned_to=self.employee,
        )
        self.ticket = Ticket.objects.create(
            reporter=self.employee,
            asset=self.asset,
            category=Ticket.Category.HARDWARE,
            title="Laptop issue",
            description="The laptop will not start.",
        )

    def test_employee_can_only_see_and_create_their_own_tickets(self):
        other_employee = get_user_model().objects.create_user(
            username="other-employee", password="test-pass"
        )
        other_ticket = Ticket.objects.create(
            reporter=other_employee,
            category=Ticket.Category.SOFTWARE,
            title="Other issue",
            description="Application error.",
        )
        self.client.force_authenticate(self.employee)

        response = self.client.get("/api/it/tickets/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.data], [self.ticket.id])

        response = self.client.post(
            "/api/it/tickets/",
            {
                "category": "software",
                "title": "New issue",
                "description": "Need access to an application.",
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["reporter"], self.employee.id)
        self.assertNotEqual(response.data["id"], other_ticket.id)

    def test_staff_dashboard_and_people_include_asset_data(self):
        Ticket.objects.create(
            reporter=self.employee,
            category=Ticket.Category.SOFTWARE,
            title="Resolved issue",
            description="Already fixed.",
            status=Ticket.Status.RESOLVED,
        )
        self.client.force_authenticate(self.admin)

        dashboard = self.client.get("/api/it/dashboard/")
        people = self.client.get("/api/it/people/")

        self.assertEqual(dashboard.status_code, 200)
        self.assertIn("inventory", dashboard.data)
        self.assertEqual(people.status_code, 200)
        employee_row = next(row for row in people.data if row["id"] == self.employee.id)
        self.assertEqual([asset["id"] for asset in employee_row["assets"]], [self.asset.id])

    def test_staff_can_claim_and_resolve_ticket(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(f"/api/it/tickets/{self.ticket.id}/claim/")

        self.assertEqual(response.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.IN_PROGRESS)
        self.assertEqual(self.ticket.assignee, self.admin)

        response = self.client.post(
            f"/api/it/tickets/{self.ticket.id}/resolve/",
            {"note": "Application access restored."},
        )
        self.assertEqual(response.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.RESOLVED)

    def test_staff_can_report_and_resolve_asset_breakage(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(
            "/api/it/incidents/",
            {"asset": self.asset.id, "broken_on": date.today().isoformat(), "reason": "Screen cracked."},
        )

        self.assertEqual(response.status_code, 201)
        incident = Incident.objects.get(pk=response.data["id"])
        self.assertEqual(incident.holder, self.employee)
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.status, Asset.Status.BROKEN)

        response = self.client.post(
            f"/api/it/incidents/{incident.id}/repair/",
            {"resolved_on": date.today().isoformat(), "resolution": "Screen replaced."},
        )

        self.assertEqual(response.status_code, 200)
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.status, Asset.Status.ASSIGNED)

    def test_employee_cannot_report_asset_breakage(self):
        self.client.force_authenticate(self.employee)

        response = self.client.post(
            "/api/it/incidents/",
            {"asset": self.asset.id, "broken_on": date.today().isoformat(), "reason": "Screen cracked."},
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Incident.objects.exists())

    def test_asset_reimport_preserves_open_breakage_status(self):
        Incident.objects.create(
            asset=self.asset,
            holder=self.employee,
            broken_on=date.today(),
            reason="Screen cracked.",
        )
        self.asset.status = Asset.Status.BROKEN
        self.asset.save(update_fields=["status"])

        ImportAssetsCommand().place(
            self.asset.tag, "laptop", "Work laptop", self.employee, date.today(), ""
        )

        self.asset.refresh_from_db()
        self.assertEqual(self.asset.status, Asset.Status.BROKEN)
