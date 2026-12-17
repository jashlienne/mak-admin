from datetime import date

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from ..management.commands.import_assets import Command as ImportAssetsCommand
from ..models import Allocation, Asset, Incident, Ticket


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


class ItOpsManageTests(APITestCase):
    """Adding, editing, retiring, deleting, correcting dates, leaving reasons and the history log."""

    def setUp(self):
        users = get_user_model()
        self.admin = users.objects.create_user(username="it-admin", password="x", is_staff=True,
                                               first_name="Jash")
        self.aina = users.objects.create_user(username="aina", password="x")
        self.client.force_authenticate(self.admin)

    def add(self, tag="LAP-9", **extra):
        body = {"tag": tag, "name": "Dell 5420", "type": "laptop", **extra}
        response = self.client.post("/api/it/assets/", body)
        self.assertEqual(response.status_code, 201, response.data)
        return Asset.objects.get(tag=tag)

    def history(self, **params):
        return self.client.get("/api/it/history/", params).data

    def test_add_asset_is_logged_with_who_did_it(self):
        asset = self.add(serial_number="SN1")
        self.assertEqual(asset.status, "in_stock")
        entry = self.history()[0]
        self.assertEqual(entry["action"], "asset_added")
        self.assertEqual(entry["actor_name"], "Jash")
        self.assertEqual(entry["asset_tag"], "LAP-9")

    def test_duplicate_tag_is_rejected(self):
        self.add()
        self.assertEqual(self.client.post("/api/it/assets/", {"tag": "LAP-9", "name": "x", "type": "laptop"}).status_code, 400)

    def test_edit_asset_logs_only_real_changes(self):
        asset = self.add()
        r = self.client.patch(f"/api/it/assets/{asset.id}/", {"name": "Dell 5430", "type": "laptop"})
        self.assertEqual(r.status_code, 200)
        entry = self.history(category="asset")[0]
        self.assertEqual(entry["action"], "asset_edited")
        self.assertEqual(entry["details"]["changes"], {"name": ["Dell 5420", "Dell 5430"]})
        count = len(self.history())
        self.client.patch(f"/api/it/assets/{asset.id}/", {"name": "Dell 5430"})  # no change, no entry
        self.assertEqual(len(self.history()), count)

    def test_status_cannot_be_set_by_editing(self):
        asset = self.add()
        self.client.patch(f"/api/it/assets/{asset.id}/", {"status": "retired", "assigned_to": self.aina.id})
        asset.refresh_from_db()
        self.assertEqual((asset.status, asset.assigned_to), ("in_stock", None))

    def test_retire_records_reason_and_date_and_blocks_held_assets(self):
        asset = self.add()
        self.client.post(f"/api/it/assets/{asset.id}/issue/", {"user": self.aina.id})
        r = self.client.post(f"/api/it/assets/{asset.id}/retire/", {"reason": "sold"})
        self.assertEqual(r.status_code, 400)
        self.client.post(f"/api/it/assets/{asset.id}/return/", {})
        r = self.client.post(f"/api/it/assets/{asset.id}/retire/",
                             {"reason": "sold", "retired_on": "2026-12-01", "note": "to staff"})
        self.assertEqual(r.status_code, 200, r.data)
        asset.refresh_from_db()
        self.assertEqual((asset.status, asset.retired_reason, str(asset.retired_on)), ("retired", "sold", "2026-12-01"))
        self.assertEqual(self.history(category="asset")[0]["details"]["note"], "to staff")

    def test_delete_only_without_history(self):
        clean = self.add("LAP-1")
        used = self.add("LAP-2")
        self.client.post(f"/api/it/assets/{used.id}/issue/", {"user": self.aina.id})
        self.assertEqual(self.client.delete(f"/api/it/assets/{used.id}/").status_code, 400)
        self.assertEqual(self.client.delete(f"/api/it/assets/{clean.id}/").status_code, 204)
        self.assertFalse(Asset.objects.filter(tag="LAP-1").exists())
        self.assertEqual(self.history(category="asset")[0]["action"], "asset_deleted")

    def test_correct_loan_dates_with_overlap_and_order_checks(self):
        asset = self.add()
        self.client.post(f"/api/it/assets/{asset.id}/issue/", {"user": self.aina.id, "issued_on": "2026-01-10"})
        self.client.post(f"/api/it/assets/{asset.id}/return/", {"returned_on": "2026-02-10", "reason": "transfer"})
        self.client.post(f"/api/it/assets/{asset.id}/issue/", {"user": self.admin.id, "issued_on": "2026-02-10"})
        first, second = Allocation.objects.order_by("issued_on")
        url = f"/api/it/allocations/{first.id}/"
        self.assertEqual(self.client.patch(url, {"returned_on": "2026-01-01"}).status_code, 400)  # before issue
        self.assertEqual(self.client.patch(url, {"returned_on": "2999-01-01"}).status_code, 400)  # future
        self.assertEqual(self.client.patch(url, {"returned_on": "2026-02-20"}).status_code, 400)  # overlaps next loan
        r = self.client.patch(url, {"returned_on": "2026-02-05", "return_reason": "offboarding"})
        self.assertEqual(r.status_code, 200, r.data)
        first.refresh_from_db()
        self.assertEqual((str(first.returned_on), first.return_reason), ("2026-02-05", "offboarding"))
        entry = self.history(category="loan")[0]
        self.assertEqual(entry["action"], "loan_edited")
        self.assertEqual(entry["details"]["changes"]["returned_on"], ["2026-02-10", "2026-02-05"])
        # an open loan can't be closed by editing, but its issue date can move (and the asset follows)
        self.assertEqual(self.client.patch(f"/api/it/allocations/{second.id}/", {"returned_on": "2026-03-01"}).status_code, 400)
        self.client.patch(f"/api/it/allocations/{second.id}/", {"issued_on": "2026-02-06"})
        asset.refresh_from_db()
        self.assertEqual(str(asset.issued_on), "2026-02-06")

    def test_correct_breakage_dates(self):
        asset = self.add()
        incident = self.client.post("/api/it/incidents/", {"asset": asset.id, "broken_on": "2026-03-01", "reason": "dropped"}).data
        url = f"/api/it/incidents/{incident['id']}/"
        self.assertEqual(self.client.patch(url, {"resolved_on": "2026-03-05"}).status_code, 400)  # still open
        self.assertEqual(self.client.patch(url, {"broken_on": "2999-01-01"}).status_code, 400)
        self.assertEqual(self.client.patch(url, {"broken_on": "2026-02-27", "reason": "dropped on stairs"}).status_code, 200)
        self.client.post(f"{url}write_off/", {"resolved_on": "2026-03-05"})
        self.assertEqual(self.client.patch(url, {"resolved_on": "2026-02-01"}).status_code, 400)  # before it broke
        self.assertEqual(self.client.patch(url, {"resolved_on": "2026-03-06"}).status_code, 200)
        actions = [e["action"] for e in self.history(category="breakage")]
        self.assertIn("breakage_edited", actions)
        self.assertIn("breakage_written_off", actions)
        asset.refresh_from_db()
        self.assertEqual((asset.status, asset.retired_reason), ("retired", "written_off"))

    def test_offboarding_records_reason_and_can_be_corrected(self):
        asset = self.add()
        self.client.post(f"/api/it/assets/{asset.id}/issue/", {"user": self.aina.id, "issued_on": "2026-12-01"})
        r = self.client.post(f"/api/it/people/{self.aina.id}/offboard/", {
            "returns": {str(asset.id): "good"}, "deactivate": True, "leaving_reason": "resigned",
            "last_day": "2026-12-12", "returned_on": "2026-12-14", "notes": "moved abroad"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        leaving = self.client.get("/api/it/offboardings/").data[0]
        self.assertEqual((leaving["reason"], leaving["last_day"], leaving["user_name"]), ("resigned", "2026-12-12", "aina"))
        self.assertFalse(get_user_model().objects.get(pk=self.aina.pk).is_active)
        done = self.history(category="person")[0]
        self.assertEqual(done["action"], "person_offboarded")
        self.assertEqual(done["details"]["assets"], ["LAP-9"])
        self.client.patch(f"/api/it/offboardings/{leaving['id']}/", {"reason": "terminated"})
        self.assertEqual(self.client.get("/api/it/offboardings/").data[0]["reason"], "terminated")
        self.assertEqual(self.history(category="person")[0]["action"], "leaving_edited")

    def test_ticket_actions_are_logged(self):
        t = self.client.post("/api/it/tickets/", {"category": "software", "title": "VPN", "description": "x"}).data
        self.client.post(f"/api/it/tickets/{t['id']}/claim/")
        self.client.post(f"/api/it/tickets/{t['id']}/resolve/", {"note": "reinstalled"})
        actions = [e["action"] for e in self.history(category="ticket")]
        self.assertEqual(actions, ["ticket_resolved", "ticket_claimed", "ticket_opened"])

    def test_history_search_limit_and_permissions(self):
        self.add("AAA-1"); self.add("BBB-2")
        self.assertEqual([e["asset_tag"] for e in self.history(q="bbb")], ["BBB-2"])
        self.assertEqual(len(self.history(limit=1)), 1)
        self.client.force_authenticate(self.aina)
        self.assertEqual(self.client.get("/api/it/history/").status_code, 403)
        self.assertEqual(self.client.post("/api/it/assets/", {"tag": "X", "name": "x", "type": "laptop"}).status_code, 403)

    def test_failed_action_leaves_no_history(self):
        asset = self.add()
        before = len(self.history())
        self.client.post(f"/api/it/assets/{asset.id}/return/", {})  # nobody holds it: 400
        self.assertEqual(len(self.history()), before)

    def test_actor_does_not_leak_between_requests(self):
        from . import audit
        self.add()
        self.assertIsNone(audit._actor.get())
