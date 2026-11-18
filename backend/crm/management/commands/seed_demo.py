from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from rest_framework.authtoken.models import Token

from crm.models import Category, Client, Event, ExpenseLine, StaffRole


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
    help = "Создаёт admin, StaffRole/Category seed и демо-данные."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="admin")
        parser.add_argument("--password", default="admin123")
        parser.add_argument("--no-demo", action="store_true", help="Только справочники и admin")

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

        token, _ = Token.objects.get_or_create(user=user)
        self.stdout.write(self.style.WARNING(f"Token: {token.key}"))

        for code, name_ru, order in STAFF_ROLES:
            StaffRole.objects.update_or_create(
                code=code,
                defaults={"name_ru": name_ru, "is_active": True, "sort_order": order},
            )
        for code, name_ru, kind in CATEGORIES:
            Category.objects.update_or_create(
                code=code, defaults={"name_ru": name_ru, "kind": kind}
            )
        self.stdout.write("Справочники StaffRole/Category готовы.")

        if options["no_demo"]:
            return

        if Event.objects.exists():
            self.stdout.write("Демо уже есть — пропускаю события.")
            return

        tz = timezone.get_current_timezone()
        base = timezone.localtime().replace(hour=18, minute=0, second=0, microsecond=0)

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
            title="Отменённый",
            starts_at=base + timedelta(days=5),
            ends_at=base + timedelta(days=5, hours=5),
            status=Event.Status.CANCELLED,
            guests=20,
            avg_check=Decimal("2000"),
        )

        waiter = StaffRole.objects.get(code="waiter")
        cook = StaffRole.objects.get(code="cook")
        ExpenseLine.objects.create(
            event=e1, kind=ExpenseLine.Kind.RENT, amount=Decimal("50000")
        )
        ExpenseLine.objects.create(
            event=e1, kind=ExpenseLine.Kind.FOOD_MEAT, amount=Decimal("80000")
        )
        ExpenseLine.objects.create(
            event=e1,
            kind=ExpenseLine.Kind.SALARY_WAITER,
            amount=Decimal("30000"),
            staff_role=waiter,
        )
        ExpenseLine.objects.create(
            event=e1,
            kind=ExpenseLine.Kind.SALARY_COOK,
            amount=Decimal("40000"),
            staff_role=cook,
        )
        ExpenseLine.objects.create(
            event=e2,
            kind=ExpenseLine.Kind.UNEXPECTED,
            amount=Decimal("15000"),
            comment="Срочный ремонт света",
        )

        self.stdout.write(self.style.SUCCESS("Демо-данные созданы."))
        self.stdout.write(
            f"Логин: {options['username']} / {options['password']}"
        )
