from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from crm.models import Client, Event, ExpenseLine, StaffRole
from crm.management.commands.seed_demo import STAFF_ROLES, CATEGORIES
from crm.models import Category


class ApiSmokeTests(APITestCase):
    def setUp(self):
        user = get_user_model().objects.create_superuser("admin", "a@b.c", "admin123")
        self.token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        for code, name, order in STAFF_ROLES:
            StaffRole.objects.create(code=code, name_ru=name, sort_order=order)
        for code, name, kind in CATEGORIES:
            Category.objects.create(code=code, name_ru=name, kind=kind)

        self.person = Client.objects.create(full_name="Иван", phone="89001112233")
        start = timezone.now() + timedelta(days=3)
        self.event = Event.objects.create(
            client=self.person,
            title="Тест",
            starts_at=start,
            ends_at=start + timedelta(hours=5),
            status=Event.Status.BOOKED,
            guests=10,
            avg_check=Decimal("1000"),
            revenue_mode=Event.RevenueMode.AVG_CHECK,
        )
        ExpenseLine.objects.create(
            event=self.event, kind=ExpenseLine.Kind.RENT, amount=Decimal("2000")
        )

    def test_health(self):
        self.client.credentials()
        r = self.client.get("/api/health/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data, {"ok": True})

    def test_phone_normalized_on_client(self):
        self.assertEqual(self.person.phone, "+79001112233")

    def test_stats_summary(self):
        r = self.client.get("/api/stats/summary/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Decimal(str(r.data["revenue_total"])), Decimal("10000"))
        self.assertEqual(Decimal(str(r.data["expenses_total"])), Decimal("2000"))
        self.assertEqual(Decimal(str(r.data["profit_total"])), Decimal("8000"))
        self.assertEqual(r.data["events_booked"], 1)

    def test_calendar_includes_cancelled_and_busy(self):
        start = timezone.now() + timedelta(days=10)
        Event.objects.create(
            client=self.person,
            title="Отмена",
            starts_at=start,
            ends_at=start + timedelta(hours=3),
            status=Event.Status.CANCELLED,
            guests=5,
            avg_check=Decimal("500"),
        )
        day = timezone.localtime(self.event.starts_at).date()
        r = self.client.get(
            f"/api/calendar/?from={day.isoformat()}&to={(day + timedelta(days=15)).isoformat()}"
        )
        self.assertEqual(r.status_code, 200)
        busy_day = next(d for d in r.data["days"] if d["date"] == day.isoformat())
        self.assertTrue(busy_day["busy"])
        statuses = {e["status"] for e in busy_day["events"]}
        self.assertIn("booked", statuses)

        cancel_day = timezone.localtime(start).date().isoformat()
        cancel_row = next(d for d in r.data["days"] if d["date"] == cancel_day)
        self.assertFalse(cancel_row["busy"])
        self.assertTrue(any(e["status"] == "cancelled" for e in cancel_row["events"]))

    def test_overlap_409(self):
        r = self.client.post(
            "/api/events/",
            {
                "client": self.person.pk,
                "title": "Конфликт",
                "starts_at": self.event.starts_at.isoformat().replace("+00:00", "Z"),
                "ends_at": self.event.ends_at.isoformat().replace("+00:00", "Z"),
                "status": "booked",
                "guests": 5,
                "avg_check": "1000",
                "revenue_mode": "avg_check",
            },
            format="json",
        )
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.data.get("code"), "overlap")

    def test_datetime_json_round_trips_instant(self):
        """API must not stamp local wall-clock with a false trailing Z."""
        from django.utils.dateparse import parse_datetime

        r = self.client.get(f"/api/events/{self.event.pk}/")
        self.assertEqual(r.status_code, 200)
        raw = r.data["starts_at"]
        self.assertIsInstance(raw, str)
        # False-Z pattern was "...T18:00:00Z" for a 15:00 UTC instant in Moscow.
        parsed = parse_datetime(raw)
        self.assertIsNotNone(parsed)
        if timezone.is_naive(parsed):
            parsed = timezone.make_aware(parsed, timezone.utc)
        self.assertEqual(parsed, self.event.starts_at)
