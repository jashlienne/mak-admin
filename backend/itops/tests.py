from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Asset, Ticket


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

    def test_staff_overview_includes_assets_and_only_unresolved_tickets(self):
        Ticket.objects.create(
            reporter=self.employee,
            category=Ticket.Category.SOFTWARE,
            title="Resolved issue",
            description="Already fixed.",
            status=Ticket.Status.RESOLVED,
        )
        self.client.force_authenticate(self.admin)

        response = self.client.get("/api/it/overview/")

        self.assertEqual(response.status_code, 200)
        employee_row = next(row for row in response.data if row["id"] == self.employee.id)
        self.assertEqual([asset["id"] for asset in employee_row["assets"]], [self.asset.id])
        self.assertEqual([ticket["id"] for ticket in employee_row["tickets"]], [self.ticket.id])

    def test_staff_can_update_ticket_status(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f"/api/it/tickets/{self.ticket.id}/",
            {"status": Ticket.Status.IN_PROGRESS},
        )

        self.assertEqual(response.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.IN_PROGRESS)
