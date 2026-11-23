from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from crm.management.commands.seed_demo import CATEGORIES, STAFF_ROLES
from crm.models import (
    Category,
    Client,
    Employee,
    Event,
    EventStaffPayment,
    ExpenseLine,
    MonthlyHallRent,
    StaffRole,
)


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
            deposit_amount=Decimal("2000"),
            amount_paid=Decimal("2000"),
            is_fully_paid=False,
        )
        ExpenseLine.objects.create(
            event=self.event, kind=ExpenseLine.Kind.FOOD_MEAT, amount=Decimal("2000")
        )
        self.employee = Employee.objects.create(
            name="Анна", role=Employee.Role.WAITER, phone="+79001110001"
        )
        EventStaffPayment.objects.create(
            event=self.event, employee=self.employee, amount=Decimal("1500")
        )
        local = timezone.localtime(self.event.starts_at)
        MonthlyHallRent.objects.create(
            year=local.year, month=local.month, amount=Decimal("5000")
        )

    def test_health(self):
        self.client.credentials()
        r = self.client.get("/api/health/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data, {"ok": True})

    def test_phone_normalized_on_client(self):
        self.assertEqual(self.person.phone, "+79001112233")

    def test_stats_summary_includes_staff_and_rent(self):
        local = timezone.localtime(self.event.starts_at)
        day = local.date()
        r = self.client.get(
            f"/api/stats/summary/?from={day.isoformat()}&to={day.isoformat()}"
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Decimal(str(r.data["revenue_total"])), Decimal("10000"))
        self.assertEqual(Decimal(str(r.data["expenses_total"])), Decimal("2000"))
        self.assertEqual(Decimal(str(r.data["staff_payments_total"])), Decimal("1500"))
        self.assertEqual(Decimal(str(r.data["hall_rent_total"])), Decimal("5000"))
        self.assertEqual(Decimal(str(r.data["profit_total"])), Decimal("1500"))
        self.assertEqual(r.data["events_booked"], 1)
        forecast = r.data["forecast"]
        self.assertEqual(Decimal(str(forecast["expected_revenue"])), Decimal("10000"))
        self.assertEqual(Decimal(str(forecast["theory_net_profit"])), Decimal("1500"))
        self.assertIn("upcoming", r.data)
        self.assertIn("realized", r.data)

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
        parsed = parse_datetime(raw)
        self.assertIsNotNone(parsed)
        if timezone.is_naive(parsed):
            parsed = timezone.make_aware(parsed, timezone.utc)
        self.assertEqual(parsed, self.event.starts_at)

    def test_employees_crud_and_role_filter(self):
        r = self.client.post(
            "/api/employees/",
            {
                "name": "Пётр",
                "role": "cook",
                "phone": "89002223344",
                "notes": "сменный",
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["role"], "cook")
        self.assertEqual(r.data["role_display"], "Повар")
        self.assertEqual(r.data["phone"], "+79002223344")
        emp_id = r.data["id"]

        r = self.client.get("/api/employees/?role=cook")
        self.assertEqual(r.status_code, 200)
        ids = [row["id"] for row in r.data["results"]]
        self.assertIn(emp_id, ids)
        self.assertTrue(all(row["role"] == "cook" for row in r.data["results"]))

        r = self.client.patch(
            f"/api/employees/{emp_id}/",
            {"is_active": False},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.data["is_active"])

    def test_hall_rents_crud_unique_month(self):
        r = self.client.post(
            "/api/hall-rents/",
            {"year": 2030, "month": 6, "amount": "99000", "comment": "июнь"},
            format="json",
        )
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Decimal(str(r.data["amount"])), Decimal("99000"))

        r2 = self.client.post(
            "/api/hall-rents/",
            {"year": 2030, "month": 6, "amount": "1000"},
            format="json",
        )
        self.assertEqual(r2.status_code, 400)

        r = self.client.get("/api/hall-rents/?year=2030&month=6")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data), 1)

    def test_event_deposits_and_staff_payments_on_detail(self):
        r = self.client.get(f"/api/events/{self.event.pk}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Decimal(str(r.data["deposit_amount"])), Decimal("2000"))
        self.assertEqual(Decimal(str(r.data["amount_paid"])), Decimal("2000"))
        self.assertFalse(r.data["is_fully_paid"])
        self.assertEqual(Decimal(str(r.data["staff_payments_total"])), Decimal("1500"))
        self.assertEqual(len(r.data["staff_payments"]), 1)
        self.assertEqual(r.data["staff_payments"][0]["employee"], self.employee.pk)

        r = self.client.patch(
            f"/api/events/{self.event.pk}/",
            {
                "amount_paid": "10000",
                "is_fully_paid": True,
            },
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["is_fully_paid"])
        self.assertEqual(Decimal(str(r.data["amount_paid"])), Decimal("10000"))

    def test_nested_staff_payments_replace_on_create(self):
        cook = Employee.objects.create(name="Повар", role=Employee.Role.COOK)
        start = timezone.now() + timedelta(days=40)
        r = self.client.post(
            "/api/events/",
            {
                "client": self.person.pk,
                "title": "С персоналом",
                "starts_at": start.isoformat(),
                "ends_at": (start + timedelta(hours=4)).isoformat(),
                "status": "booked",
                "guests": 20,
                "avg_check": "2000",
                "revenue_mode": "avg_check",
                "deposit_amount": "5000",
                "amount_paid": "5000",
                "staff_payments": [
                    {"employee": cook.pk, "amount": "8000", "comment": "смена"},
                ],
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        event_id = r.data["id"]
        detail = self.client.get(f"/api/events/{event_id}/")
        self.assertEqual(len(detail.data["staff_payments"]), 1)
        self.assertEqual(
            Decimal(str(detail.data["staff_payments_total"])), Decimal("8000")
        )
        self.assertEqual(
            Decimal(str(detail.data["profit"])),
            Decimal("40000") - Decimal("8000"),
        )

    def test_reject_legacy_rent_and_salary_kinds(self):
        r = self.client.post(
            f"/api/events/{self.event.pk}/expenses/",
            {"kind": "rent", "amount": "1000"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)

        r = self.client.post(
            f"/api/events/{self.event.pk}/expenses/",
            {"kind": "salary_waiter", "amount": "1000"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)

    def test_forecast_include_drafts(self):
        start = timezone.now() + timedelta(days=15)
        Event.objects.create(
            client=self.person,
            title="Черновик",
            starts_at=start,
            ends_at=start + timedelta(hours=3),
            status=Event.Status.DRAFT,
            guests=5,
            avg_check=Decimal("1000"),
            revenue_mode=Event.RevenueMode.AVG_CHECK,
        )
        day0 = timezone.localtime(self.event.starts_at).date()
        day1 = timezone.localtime(start).date()
        r = self.client.get(
            f"/api/stats/summary/?from={day0.isoformat()}&to={day1.isoformat()}&include_drafts=true"
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(
            r.data["forecast"]["statuses_included"], ["booked", "draft", "hold"]
        )
        self.assertEqual(r.data["forecast"]["events_count"], 2)
        self.assertEqual(
            Decimal(str(r.data["forecast"]["expected_revenue"])), Decimal("15000")
        )
