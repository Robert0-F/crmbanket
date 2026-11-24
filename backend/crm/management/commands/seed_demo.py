from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from rest_framework.authtoken.models import Token

from accounts.models import UserProfile
from accounts.roles import ensure_profile
from crm.models import (
    Category,
    Client,
    Employee,
    Event,
    EventStaffPayment,
    ExpenseLine,
    HallSettings,
    MonthlyHallRent,
    StaffRole,
)


STAFF_ROLES = [
    ("waiter", "Официант", 10),
    ("cook", "Повар", 20),
    ("hostess", "Хостес", 30),
    ("cleaner", "Уборщик", 40),
    ("manager", "Менеджер", 50),
    ("dj", "Диджей", 60),
    ("decorator", "Декоратор", 70),
]

CATEGORIES = [
    ("wedding", "Свадьба", Category.Kind.EVENT_TYPE),
    ("birthday", "День рождения", Category.Kind.EVENT_TYPE),
    ("corporate", "Корпоратив", Category.Kind.EVENT_TYPE),
    ("other_event", "Другое", Category.Kind.EVENT_TYPE),
]


class Command(BaseCommand):
    help = (
        "Создаёт owner admin, demo manager, справочники и демо-данные (wave 3)."
    )

    def add_arguments(self, parser):
        parser.add_argument("--username", default="admin")
        parser.add_argument("--password", default="admin123")
        parser.add_argument("--manager-username", default="manager")
        parser.add_argument("--manager-password", default="manager123")
        parser.add_argument("--no-demo", action="store_true", help="Только справочники и users")

    def handle(self, *args, **options):
        User = get_user_model()
        user, created = User.objects.get_or_create(
            username=options["username"],
            defaults={
                "is_staff": True,
                "is_superuser": True,
                "email": "admin@crmbanket.local",
            },
        )
        if created:
            user.set_password(options["password"])
            user.save()
            self.stdout.write(self.style.SUCCESS(f"Создан admin: {user.username}"))
        else:
            self.stdout.write(f"Admin уже есть: {user.username}")

        profile = ensure_profile(user)
        if profile.role != UserProfile.Role.OWNER:
            profile.role = UserProfile.Role.OWNER
            profile.full_name = profile.full_name or "Владелец зала"
            profile.save(update_fields=["role", "full_name"])
        elif not profile.full_name:
            profile.full_name = "Владелец зала"
            profile.save(update_fields=["full_name"])

        # Migrate any legacy staff/superuser without profile → owner
        for legacy in User.objects.filter(is_staff=True).exclude(
            profile__role=UserProfile.Role.OWNER
        ):
            p = ensure_profile(legacy)
            if p.role != UserProfile.Role.OWNER and legacy.username != options["manager_username"]:
                p.role = UserProfile.Role.OWNER
                p.save(update_fields=["role"])

        token, _ = Token.objects.get_or_create(user=user)
        self.stdout.write(self.style.WARNING(f"Owner Token: {token.key}"))

        mgr, mgr_created = User.objects.get_or_create(
            username=options["manager_username"],
            defaults={
                "is_staff": False,
                "is_superuser": False,
                "email": "manager@crmbanket.local",
            },
        )
        if mgr_created:
            mgr.set_password(options["manager_password"])
            mgr.save()
            self.stdout.write(
                self.style.SUCCESS(f"Создан manager: {mgr.username}")
            )
        else:
            self.stdout.write(f"Manager уже есть: {mgr.username}")
        UserProfile.objects.update_or_create(
            user=mgr,
            defaults={
                "role": UserProfile.Role.MANAGER,
                "full_name": "Мария Менеджерова",
            },
        )
        mgr_token, _ = Token.objects.get_or_create(user=mgr)
        self.stdout.write(self.style.WARNING(f"Manager Token: {mgr_token.key}"))

        HallSettings.get_solo()

        for code, name_ru, order in STAFF_ROLES:
            StaffRole.objects.update_or_create(
                code=code,
                defaults={"name_ru": name_ru, "is_active": True, "sort_order": order},
            )
        for code, name_ru, kind in CATEGORIES:
            Category.objects.update_or_create(
                code=code, defaults={"name_ru": name_ru, "kind": kind}
            )
        self.stdout.write("Справочники StaffRole/Category/HallSettings готовы.")

        if options["no_demo"]:
            self.stdout.write(
                f"Логин owner: {options['username']} / {options['password']}"
            )
            self.stdout.write(
                f"Логин manager: {options['manager_username']} / {options['manager_password']}"
            )
            return

        if Event.objects.exists():
            self.stdout.write("Демо уже есть — пропускаю события.")
            self.stdout.write(
                f"Логин owner: {options['username']} / {options['password']}"
            )
            self.stdout.write(
                f"Логин manager: {options['manager_username']} / {options['manager_password']}"
            )
            return

        base = timezone.localtime().replace(hour=18, minute=0, second=0, microsecond=0)
        now_local = timezone.localtime()

        emp_waiter = Employee.objects.create(
            name="Анна Официантова",
            role=Employee.Role.WAITER,
            phone="+79001110001",
        )
        emp_cook = Employee.objects.create(
            name="Пётр Поваров",
            role=Employee.Role.COOK,
            phone="+79001110002",
        )
        Employee.objects.create(
            name="Ольга Менеджерова",
            role=Employee.Role.MANAGER,
            phone="+79001110003",
        )

        MonthlyHallRent.objects.update_or_create(
            year=now_local.year,
            month=now_local.month,
            defaults={"amount": Decimal("120000"), "comment": "Аренда текущего месяца"},
        )
        next_month = (now_local.replace(day=1) + timedelta(days=32)).replace(day=1)
        MonthlyHallRent.objects.update_or_create(
            year=next_month.year,
            month=next_month.month,
            defaults={"amount": Decimal("120000"), "comment": "Аренда следующего месяца"},
        )

        c1 = Client.objects.create(
            full_name="Иван Петров", phone="+79001234567", notes="VIP"
        )
        c2 = Client.objects.create(
            full_name="Мария Сидорова", phone="+79001112233"
        )
        c3 = Client.objects.create(full_name="ООО Ромашка", phone="89005556677")

        wedding = Category.objects.get(code="wedding")
        corp = Category.objects.get(code="corporate")

        e1 = Event.objects.create(
            client=c1,
            title="Свадьба",
            starts_at=base + timedelta(days=10),
            ends_at=base + timedelta(days=10, hours=5),
            status=Event.Status.BOOKED,
            guests=80,
            avg_check=Decimal("4500"),
            revenue_mode=Event.RevenueMode.AVG_CHECK,
            source=Event.Source.MANUAL,
            deposit_amount=Decimal("50000"),
            deposit_paid_at=now_local.date(),
            amount_paid=Decimal("50000"),
            is_fully_paid=False,
        )
        e1.categories.add(wedding)

        e2 = Event.objects.create(
            client=c2,
            title="Корпоратив",
            starts_at=base + timedelta(days=20, hours=-1),
            ends_at=base + timedelta(days=20, hours=4),
            status=Event.Status.BOOKED,
            guests=40,
            banquet_total=Decimal("250000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            source=Event.Source.TELEGRAM,
            deposit_amount=Decimal("100000"),
            deposit_paid_at=now_local.date(),
            amount_paid=Decimal("250000"),
            is_fully_paid=True,
        )
        e2.categories.add(corp)

        Event.objects.create(
            client=c3,
            title="Черновик ДР",
            starts_at=base + timedelta(days=25),
            ends_at=base + timedelta(days=25, hours=5),
            status=Event.Status.DRAFT,
            guests=30,
            avg_check=Decimal("3000"),
            revenue_mode=Event.RevenueMode.AVG_CHECK,
        )

        Event.objects.create(
            client=c1,
            title="Холд пример",
            starts_at=base + timedelta(days=12),
            ends_at=base + timedelta(days=12, hours=4),
            status=Event.Status.HOLD,
            guests=25,
            avg_check=Decimal("3500"),
            revenue_mode=Event.RevenueMode.AVG_CHECK,
            hold_expires_at=now_local + timedelta(hours=36),
        )

        Event.objects.create(
            client=c1,
            title="Отменённый",
            starts_at=base + timedelta(days=5),
            ends_at=base + timedelta(days=5, hours=5),
            status=Event.Status.CANCELLED,
            guests=20,
            avg_check=Decimal("2000"),
        )

        ExpenseLine.objects.create(
            event=e1, kind=ExpenseLine.Kind.FOOD_MEAT, amount=Decimal("80000")
        )
        ExpenseLine.objects.create(
            event=e2,
            kind=ExpenseLine.Kind.UNEXPECTED,
            amount=Decimal("15000"),
            comment="Срочный ремонт света",
        )

        # Per working day: waiter ~4000, cook ~5500
        EventStaffPayment.objects.create(
            event=e1, employee=emp_waiter, amount=Decimal("4000")
        )
        EventStaffPayment.objects.create(
            event=e1, employee=emp_cook, amount=Decimal("5500")
        )
        # Second day for waiter (staff-days demo)
        EventStaffPayment.objects.create(
            event=e2, employee=emp_waiter, amount=Decimal("4000")
        )

        self.stdout.write(self.style.SUCCESS("Демо-данные созданы."))
        self.stdout.write(
            f"Логин owner: {options['username']} / {options['password']}"
        )
        self.stdout.write(
            f"Логин manager: {options['manager_username']} / {options['manager_password']}"
        )
