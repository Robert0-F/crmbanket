from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from accounts.models import UserProfile
from crm.management.commands.seed_demo import CATEGORIES, STAFF_ROLES
from crm.models import (
    AvailabilityShare,
    Category,
    Client,
    Employee,
    Event,
    EventLog,
    EventStaffPayment,
    HallSettings,
    StaffRole,
)
from crm.services.holds import expire_holds


class Wave3AuthAndManagersTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_superuser("admin", "a@b.c", "admin123")
        UserProfile.objects.create(
            user=self.owner, role=UserProfile.Role.OWNER, full_name="Владелец"
        )
        self.owner_token = Token.objects.create(user=self.owner)

        self.manager = User.objects.create_user("manager", password="manager123")
        UserProfile.objects.create(
            user=self.manager,
            role=UserProfile.Role.MANAGER,
            full_name="Мария Менеджерова",
        )
        self.manager_token = Token.objects.create(user=self.manager)

        for code, name, order in STAFF_ROLES:
            StaffRole.objects.create(code=code, name_ru=name, sort_order=order)
        for code, name, kind in CATEGORIES:
            Category.objects.create(code=code, name_ru=name, kind=kind)

        self.person = Client.objects.create(full_name="Иван", phone="89001112233")
        HallSettings.get_solo()

    def _auth(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_login_returns_role(self):
        self.client.credentials()
        r = self.client.post(
            "/api/auth/login/",
            {"username": "admin", "password": "admin123"},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["role"], "owner")
        self.assertEqual(r.data["user"]["role"], "owner")

        r = self.client.post(
            "/api/auth/login/",
            {"username": "manager", "password": "manager123"},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["role"], "manager")

    def test_inactive_manager_cannot_login(self):
        self.manager.is_active = False
        self.manager.save()
        self.client.credentials()
        r = self.client.post(
            "/api/auth/login/",
            {"username": "manager", "password": "manager123"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)

    def test_inactive_manager_token_forbidden(self):
        self.manager.is_active = False
        self.manager.save()
        self._auth(self.manager_token)
        r = self.client.get("/api/clients/")
        self.assertEqual(r.status_code, 403)

    def test_manager_crud_owner_only(self):
        self._auth(self.owner_token)
        r = self.client.post(
            "/api/users/managers/",
            {
                "username": "mgr2",
                "full_name": "Второй",
                "password": "secret12",
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["role"], "manager")
        mgr_id = r.data["id"]

        r = self.client.get("/api/users/managers/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(any(row["id"] == mgr_id for row in r.data))

        r = self.client.patch(
            f"/api/users/managers/{mgr_id}/",
            {"full_name": "Второй М.", "is_active": False},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.data["is_active"])

        r = self.client.post(
            f"/api/users/managers/{mgr_id}/reset-password/",
            {"password": "newpass99"},
            format="json",
        )
        self.assertEqual(r.status_code, 200)

        self._auth(self.manager_token)
        r = self.client.get("/api/users/managers/")
        self.assertEqual(r.status_code, 403)

    def test_manager_forbidden_on_owner_endpoints(self):
        self._auth(self.manager_token)
        for url in (
            "/api/stats/summary/",
            "/api/hall-rents/",
            "/api/reports/staff-days/?from=2026-01-01&to=2026-12-31",
        ):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 403, url)

        r = self.client.post(
            "/api/employees/",
            {"name": "X", "role": "cook"},
            format="json",
        )
        self.assertEqual(r.status_code, 403)

    def test_manager_can_read_employees_and_calendar(self):
        Employee.objects.create(name="Анна", role=Employee.Role.WAITER)
        self._auth(self.manager_token)
        r = self.client.get("/api/employees/")
        self.assertEqual(r.status_code, 200)
        day = timezone.localdate()
        r = self.client.get(
            f"/api/calendar/?from={day.isoformat()}&to={(day + timedelta(days=7)).isoformat()}"
        )
        self.assertEqual(r.status_code, 200)


class Wave3StaffDaysHoldShareTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_superuser("admin", "a@b.c", "admin123")
        UserProfile.objects.create(user=self.owner, role=UserProfile.Role.OWNER)
        self.owner_token = Token.objects.create(user=self.owner)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.owner_token.key}")

        self.person = Client.objects.create(full_name="Клиент", phone="+79001112233")
        self.waiter = Employee.objects.create(name="Анна", role=Employee.Role.WAITER)
        self.cook = Employee.objects.create(name="Пётр", role=Employee.Role.COOK)
        HallSettings.get_solo()

        base = timezone.now() + timedelta(days=3)
        self.e1 = Event.objects.create(
            client=self.person,
            title="A",
            starts_at=base,
            ends_at=base + timedelta(hours=4),
            status=Event.Status.BOOKED,
            guests=10,
            avg_check=Decimal("1000"),
        )
        self.e2 = Event.objects.create(
            client=self.person,
            title="B",
            starts_at=base + timedelta(days=2),
            ends_at=base + timedelta(days=2, hours=4),
            status=Event.Status.HOLD,
            guests=5,
            avg_check=Decimal("1000"),
            hold_expires_at=timezone.now() + timedelta(hours=10),
        )
        self.e_cancelled = Event.objects.create(
            client=self.person,
            title="C",
            starts_at=base + timedelta(days=1),
            ends_at=base + timedelta(days=1, hours=3),
            status=Event.Status.CANCELLED,
            guests=5,
            avg_check=Decimal("500"),
        )
        EventStaffPayment.objects.create(
            event=self.e1, employee=self.waiter, amount=Decimal("1000")
        )
        EventStaffPayment.objects.create(
            event=self.e2, employee=self.waiter, amount=Decimal("1000")
        )
        EventStaffPayment.objects.create(
            event=self.e_cancelled, employee=self.cook, amount=Decimal("1000")
        )
        EventStaffPayment.objects.create(
            event=self.e1, employee=self.cook, amount=Decimal("2000")
        )

    def test_staff_days_report(self):
        d0 = timezone.localtime(self.e1.starts_at).date()
        d1 = timezone.localtime(self.e2.starts_at).date()
        r = self.client.get(
            f"/api/reports/staff-days/?from={d0.isoformat()}&to={d1.isoformat()}"
        )
        self.assertEqual(r.status_code, 200)
        by_name = {row["name"]: row for row in r.data}
        self.assertEqual(by_name["Анна"]["days_count"], 2)
        self.assertEqual(len(by_name["Анна"]["dates"]), 2)
        self.assertEqual(by_name["Пётр"]["days_count"], 1)
        self.assertEqual(Decimal(by_name["Анна"]["earnings_total"]), Decimal("2000"))
        self.assertEqual(Decimal(by_name["Пётр"]["earnings_total"]), Decimal("2000"))
        # cancelled event payment ignored for cook's second day
        self.assertNotIn(
            timezone.localtime(self.e_cancelled.starts_at).date().isoformat(),
            by_name["Пётр"]["dates"],
        )

    def test_staff_days_overview_and_employee(self):
        d0 = timezone.localtime(self.e1.starts_at).date()
        d1 = timezone.localtime(self.e2.starts_at).date()
        r = self.client.get(
            f"/api/reports/staff-days/overview/?from={d0.isoformat()}&to={d1.isoformat()}"
        )
        self.assertEqual(r.status_code, 200)
        by_date = {row["date"]: row for row in r.data}
        day1 = timezone.localtime(self.e1.starts_at).date().isoformat()
        day2 = timezone.localtime(self.e2.starts_at).date().isoformat()
        self.assertEqual(by_date[day1]["staff_count"], 2)
        names = {s["name"] for s in by_date[day1]["staff"]}
        self.assertEqual(names, {"Анна", "Пётр"})
        self.assertEqual(by_date[day2]["staff_count"], 1)
        self.assertEqual(by_date[day2]["staff"][0]["name"], "Анна")

        r2 = self.client.get(
            f"/api/reports/staff-days/employee/{self.waiter.pk}/"
            f"?from={d0.isoformat()}&to={d1.isoformat()}"
        )
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.data["days_count"], 2)
        self.assertEqual(Decimal(r2.data["earnings_total"]), Decimal("2000"))
        self.assertEqual(len(r2.data["dates"]), 2)

    def test_staff_days_owner_only(self):
        User = get_user_model()
        mgr = User.objects.create_user("mgr2", password="pass1234")
        UserProfile.objects.create(
            user=mgr, role=UserProfile.Role.MANAGER, full_name="Менеджер"
        )
        tok = Token.objects.create(user=mgr)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {tok.key}")
        day = timezone.localdate()
        for path in (
            f"/api/reports/staff-days/?from={day}&to={day}",
            f"/api/reports/staff-days/overview/?from={day}&to={day}",
            f"/api/reports/staff-days/employee/{self.waiter.pk}/?from={day}&to={day}",
        ):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 403, path)

    def test_event_created_by_and_status_labels(self):
        UserProfile.objects.filter(user=self.owner).update(full_name="Владелец зала")
        start = timezone.now() + timedelta(days=50)
        r = self.client.post(
            "/api/events/",
            {
                "client": self.person.pk,
                "title": "Новое",
                "starts_at": start.isoformat(),
                "ends_at": (start + timedelta(hours=3)).isoformat(),
                "status": "hold",
                "guests": 8,
                "avg_check": "1000",
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["created_by"], self.owner.pk)
        self.assertEqual(r.data["created_by_name"], "Владелец зала")
        self.assertEqual(Event.Status.HOLD.label, "Бронь")
        self.assertEqual(Event.Status.BOOKED.label, "Подтверждено")
        self.assertEqual(Event.Status.CANCELLED.label, "Отменено")
        self.assertEqual(Event.Status.DRAFT.label, "Черновик")

    def test_hold_create_and_expire(self):
        start = timezone.now() + timedelta(days=30)
        r = self.client.post(
            "/api/events/",
            {
                "client": self.person.pk,
                "title": "Холд",
                "starts_at": start.isoformat(),
                "ends_at": (start + timedelta(hours=3)).isoformat(),
                "status": "hold",
                "guests": 8,
                "avg_check": "1000",
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["status"], "hold")
        self.assertIsNotNone(r.data["hold_expires_at"])
        event_id = r.data["id"]

        event = Event.objects.get(pk=event_id)
        event.hold_expires_at = timezone.now() - timedelta(minutes=1)
        event.save(update_fields=["hold_expires_at"])
        expired = expire_holds()
        self.assertTrue(any(e.pk == event_id for e in expired))
        event.refresh_from_db()
        self.assertEqual(event.status, Event.Status.DRAFT)
        self.assertTrue(EventLog.objects.filter(event=event).exists())

    def test_hold_with_deposit_not_expired(self):
        start = timezone.now() + timedelta(days=40)
        event = Event.objects.create(
            client=self.person,
            title="Холд с депозитом",
            starts_at=start,
            ends_at=start + timedelta(hours=3),
            status=Event.Status.HOLD,
            guests=8,
            avg_check=Decimal("1000"),
            deposit_amount=Decimal("5000"),
            deposit_paid_at=timezone.localdate(),
            amount_paid=Decimal("5000"),
            hold_expires_at=timezone.now() - timedelta(hours=1),
        )
        expired = expire_holds()
        self.assertFalse(any(e.pk == event.pk for e in expired))
        event.refresh_from_db()
        self.assertEqual(event.status, Event.Status.HOLD)

    def test_soft_warning_hold_overlap_not_409(self):
        start = self.e2.starts_at
        r = self.client.post(
            "/api/events/",
            {
                "client": self.person.pk,
                "title": "Другой холд",
                "starts_at": start.isoformat(),
                "ends_at": self.e2.ends_at.isoformat(),
                "status": "hold",
                "guests": 3,
                "avg_check": "1000",
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        self.assertTrue(any(w["code"].startswith("overlap") for w in r.data["warnings"]))

    def test_booked_booked_still_409(self):
        r = self.client.post(
            "/api/events/",
            {
                "client": self.person.pk,
                "title": "Конфликт",
                "starts_at": self.e1.starts_at.isoformat(),
                "ends_at": self.e1.ends_at.isoformat(),
                "status": "booked",
                "guests": 5,
                "avg_check": "1000",
            },
            format="json",
        )
        self.assertEqual(r.status_code, 409)

    def test_density_warning(self):
        settings = HallSettings.get_solo()
        settings.max_events_per_day = 1
        settings.save()
        # e1 already on its day; creating another non-cancelled same day → warning
        start = self.e1.starts_at + timedelta(hours=5)
        r = self.client.post(
            "/api/events/",
            {
                "client": self.person.pk,
                "title": "Плотный",
                "starts_at": start.isoformat(),
                "ends_at": (start + timedelta(hours=2)).isoformat(),
                "status": "draft",
                "guests": 5,
                "avg_check": "1000",
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        codes = {w["code"] for w in r.data["warnings"]}
        self.assertIn("density_events", codes)

    def test_availability_share_public(self):
        d0 = timezone.localdate()
        r = self.client.post(
            "/api/availability-shares/",
            {
                "date_from": d0.isoformat(),
                "date_to": (d0 + timedelta(days=14)).isoformat(),
                "ttl_days": 7,
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        token = r.data["token"]
        self.client.credentials()
        pub = self.client.get(f"/api/public/availability/{token}/")
        self.assertEqual(pub.status_code, 200)
        self.assertIn("days", pub.data)
        for day in pub.data["days"]:
            self.assertIn("date", day)
            self.assertIn("busy", day)
            self.assertNotIn("client_name", day)
            self.assertNotIn("events", day)

        # revoke
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.owner_token.key}")
        share_id = r.data["id"]
        del_r = self.client.delete(f"/api/availability-shares/{share_id}/")
        self.assertEqual(del_r.status_code, 204)
        self.client.credentials()
        gone = self.client.get(f"/api/public/availability/{token}/")
        self.assertEqual(gone.status_code, 410)

    def test_manager_event_hides_pnl(self):
        User = get_user_model()
        manager = User.objects.create_user("mgr", password="x")
        UserProfile.objects.create(user=manager, role=UserProfile.Role.MANAGER)
        token = Token.objects.create(user=manager)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        r = self.client.get(f"/api/events/{self.e1.pk}/")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("profit", r.data)
        self.assertNotIn("revenue", r.data)
        self.assertNotIn("expenses_total", r.data)
        self.assertIn("deposit_amount", r.data)
        self.assertIn("staff_payments", r.data)


class Wave3ManagerSettingsTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.manager = User.objects.create_user("manager", password="manager123")
        UserProfile.objects.create(user=self.manager, role=UserProfile.Role.MANAGER)
        self.token = Token.objects.create(user=self.manager)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        HallSettings.get_solo()

    def test_manager_reads_settings_cannot_patch(self):
        r = self.client.get("/api/hall-settings/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("default_hold_hours", r.data)
        r = self.client.patch(
            "/api/hall-settings/",
            {"default_hold_hours": 12},
            format="json",
        )
        self.assertEqual(r.status_code, 403)
