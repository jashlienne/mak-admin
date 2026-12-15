from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.staff_calendar.models import ActivityLog, Event


class EventApiTests(APITestCase):
    payload = {
        "title": "Standup",
        "event_type": "meeting",
        "starts_at": "2026-12-01T09:00:00+08:00",
        "ends_at": "2026-12-01T09:15:00+08:00",
    }

    def setUp(self):
        users = get_user_model().objects
        self.owner = users.create_user("owner", is_staff=True)
        self.other = users.create_user("other", is_staff=True)
        self.outsider = users.create_user("outsider")

    def create_event(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/events/", self.payload, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["id"]

    def test_non_staff_is_blocked(self):
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get("/api/events/").status_code, 403)

    def test_create_writes_a_log(self):
        self.create_event()
        self.assertEqual(ActivityLog.objects.get().action, "created")

    def test_other_staff_can_view_but_not_delete(self):
        event_id = self.create_event()
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(f"/api/events/{event_id}/").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/events/{event_id}/").status_code, 403)

    def test_log_survives_delete(self):
        event_id = self.create_event()
        self.assertEqual(self.client.delete(f"/api/events/{event_id}/").status_code, 204)
        self.assertFalse(Event.objects.exists())
        self.assertEqual(ActivityLog.objects.count(), 2)

    def test_end_before_start_is_rejected(self):
        self.client.force_authenticate(self.owner)
        bad = {**self.payload, "ends_at": "2026-12-01T08:00:00+08:00"}
        self.assertEqual(self.client.post("/api/events/", bad, format="json").status_code, 400)

    def test_bad_range_is_rejected(self):
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get("/api/events/?start=nope").status_code, 400)
