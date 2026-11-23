"""
Rich public-sales showcase seed: busy Nov + Dec 2026 (Europe/Moscow).

Idempotent by default (skips if showcase marker event exists).
Use --clear to wipe CRM transactional data and reseed.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone
from rest_framework.authtoken.models import Token

from crm.api.demo import DEMO_VIEWER_USERNAME, ensure_demo_viewer
from crm.models import (
    Category,
    Client,
    Employee,
    Event,
    EventStaffPayment,
    ExpenseLine,
    HallSettings,
    MonthlyHallRent,
)


SHOWCASE_MARKER = "SHOWCASE_SEED_2026_NOV_DEC"
TZ = timezone.get_current_timezone()


def _aware(year, month, day, hour=18, minute=0):
    return timezone.make_aware(datetime(year, month, day, hour, minute), TZ)


class Command(BaseCommand):
    help = (
        "Сиды витрины: ноябрь–декабрь 2026, реалистичный загруженный зал "
        "(идемпотентно; --clear пересоздаёт)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Удалить события/клиентов/расходы/аренду/сотрудников и засеять заново",
        )
        parser.add_argument("--username", default="admin")
        parser.add_argument("--password", default="admin123")
        parser.add_argument("--manager-username", default="manager")
        parser.add_argument("--manager-password", default="manager123")

    def handle(self, *args, **options):
        # Base users + catalogs (owner/manager/roles/categories)
        call_command(
            "seed_demo",
            username=options["username"],
            password=options["password"],
            manager_username=options["manager_username"],
            manager_password=options["manager_password"],
            no_demo=True,
        )
        ensure_demo_viewer()

        if options["clear"]:
            self._clear_transactional()
            self.stdout.write(self.style.WARNING("Транзакционные данные очищены."))
        elif Event.objects.filter(notes__contains=SHOWCASE_MARKER).exists():
            self.stdout.write("Витрина уже засеяна — пропускаю (передайте --clear).")
            self._print_creds(options)
            return
        elif Event.objects.exists():
            # Old thin seed_demo data — replace with showcase
            self.stdout.write("Найдены старые демо-события — заменяю витриной.")
            self._clear_transactional()

        self._seed_showcase()
        self.stdout.write(self.style.SUCCESS("Витрина Nov/Dec 2026 готова."))
        self._print_creds(options)

    def _print_creds(self, options):
        User = get_user_model()
        owner = User.objects.filter(username=options["username"]).first()
        if owner:
            tok, _ = Token.objects.get_or_create(user=owner)
            self.stdout.write(self.style.WARNING(f"Owner Token: {tok.key}"))
        demo_user = User.objects.filter(username=DEMO_VIEWER_USERNAME).first()
        if demo_user:
            tok, _ = Token.objects.get_or_create(user=demo_user)
            self.stdout.write(self.style.WARNING(f"Demo viewer Token: {tok.key}"))
        self.stdout.write(
            f"Логин owner: {options['username']} / {options['password']}"
        )
        self.stdout.write(
            f"Логин manager: {options['manager_username']} / {options['manager_password']}"
        )
        self.stdout.write("Публичная витрина: GET /api/demo/session/ → /demo")

    def _clear_transactional(self):
        EventStaffPayment.objects.all().delete()
        ExpenseLine.objects.all().delete()
        Event.objects.all().delete()
        Client.objects.all().delete()
        Employee.objects.all().delete()
        MonthlyHallRent.objects.all().delete()

    def _seed_showcase(self):
        User = get_user_model()
        owner = User.objects.get(username="admin")
        manager = User.objects.filter(username="manager").first()
        HallSettings.get_solo()

        wedding = Category.objects.get(code="wedding")
        birthday = Category.objects.get(code="birthday")
        corp = Category.objects.get(code="corporate")
        other = Category.objects.get(code="other_event")

        employees = {
            "anna": Employee.objects.create(
                name="Анна Соколова", role=Employee.Role.WAITER, phone="+79031110001"
            ),
            "daria": Employee.objects.create(
                name="Дарья Крылова", role=Employee.Role.WAITER, phone="+79031110002"
            ),
            "igor": Employee.objects.create(
                name="Игорь Белов", role=Employee.Role.COOK, phone="+79031110003"
            ),
            "marina": Employee.objects.create(
                name="Марина Орлова", role=Employee.Role.COOK, phone="+79031110004"
            ),
            "olga": Employee.objects.create(
                name="Ольга Менеджерова",
                role=Employee.Role.MANAGER,
                phone="+79031110005",
            ),
        }

        MonthlyHallRent.objects.update_or_create(
            year=2026,
            month=11,
            defaults={"amount": Decimal("145000"), "comment": "Аренда зала · ноябрь"},
        )
        MonthlyHallRent.objects.update_or_create(
            year=2026,
            month=12,
            defaults={"amount": Decimal("145000"), "comment": "Аренда зала · декабрь"},
        )

        clients_spec = [
            ("Алексей Морозов", "+79032001001", "VIP, любит тихие банкеты"),
            ("Елена Кузнецова", "+79032001002", ""),
            ("ООО Северный Ветер", "+79032001003", "Корпоративы"),
            ("Ирина Васильева", "+79032001004", ""),
            ("Павел Николаев", "+79032001005", "Повторный клиент"),
            ("ООО Альфа-Трейд", "+79032001006", "НГ корпоратив"),
            ("Наталья Фёдорова", "+79032001007", ""),
            ("Дмитрий Орлов", "+79032001008", ""),
            ("Светлана Белова", "+79032001009", "Свадьба"),
            ("ООО Горизонт", "+79032001010", ""),
            ("Антон Григорьев", "+79032001011", ""),
            ("Мария Лебедева", "+79032001012", ""),
            ("ООО ТехноПарк", "+79032001013", "Декабрьский корпоратив"),
            ("Юлия Савельева", "+79032001014", ""),
            ("Роман Жуков", "+79032001015", ""),
            ("ООО Квант", "+79032001016", ""),
            ("Татьяна Ершова", "+79032001017", ""),
            ("Кирилл Панов", "+79032001018", ""),
        ]
        clients = []
        for name, phone, notes in clients_spec:
            clients.append(Client.objects.create(full_name=name, phone=phone, notes=notes))

        def mk_event(
            *,
            client,
            title,
            starts,
            ends,
            status,
            cats,
            guests=None,
            avg_check=None,
            banquet_total=None,
            revenue_mode=Event.RevenueMode.AVG_CHECK,
            deposit=None,
            deposit_paid=None,
            amount_paid=None,
            fully_paid=False,
            hold_expires=None,
            source=Event.Source.MANUAL,
            notes="",
            created_by=None,
            expenses=None,
            staff=None,
        ):
            ev = Event.objects.create(
                client=client,
                title=title,
                starts_at=starts,
                ends_at=ends,
                status=status,
                guests=guests,
                avg_check=avg_check,
                banquet_total=banquet_total,
                revenue_mode=revenue_mode,
                deposit_amount=deposit,
                deposit_paid_at=deposit_paid,
                amount_paid=amount_paid,
                is_fully_paid=fully_paid,
                hold_expires_at=hold_expires,
                source=source,
                notes=f"{notes}\n{SHOWCASE_MARKER}".strip(),
                created_by=created_by or owner,
            )
            if cats:
                ev.categories.set(cats)
            for kind, amount, comment in expenses or []:
                ExpenseLine.objects.create(
                    event=ev, kind=kind, amount=Decimal(str(amount)), comment=comment or ""
                )
            for emp_key, amount in staff or []:
                EventStaffPayment.objects.create(
                    event=ev,
                    employee=employees[emp_key],
                    amount=Decimal(str(amount)),
                )
            return ev

        # ——— November 2026 (past + leftovers) ———
        mk_event(
            client=clients[0],
            title="День рождения · Морозов",
            starts=_aware(2026, 11, 1, 17),
            ends=_aware(2026, 11, 1, 23),
            status=Event.Status.BOOKED,
            cats=[birthday],
            guests=45,
            avg_check=Decimal("3200"),
            deposit=Decimal("40000"),
            deposit_paid=_aware(2026, 10, 20).date(),
            amount_paid=Decimal("144000"),
            fully_paid=True,
            expenses=[
                (ExpenseLine.Kind.FOOD_MEAT, 38000, ""),
                (ExpenseLine.Kind.FOOD_SWEET, 12000, "Торт"),
            ],
            staff=[("anna", 18000), ("igor", 22000)],
        )
        mk_event(
            client=clients[1],
            title="Юбилей 50 лет",
            starts=_aware(2026, 11, 5, 18),
            ends=_aware(2026, 11, 5, 23),
            status=Event.Status.BOOKED,
            cats=[birthday],
            guests=70,
            banquet_total=Decimal("280000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("80000"),
            deposit_paid=_aware(2026, 10, 28).date(),
            amount_paid=Decimal("280000"),
            fully_paid=True,
            expenses=[
                (ExpenseLine.Kind.FOOD_MEAT, 65000, ""),
                (ExpenseLine.Kind.FOOD_FRUIT, 15000, ""),
                (ExpenseLine.Kind.FOOD_VEG, 9000, ""),
            ],
            staff=[("anna", 25000), ("daria", 20000), ("igor", 30000), ("olga", 15000)],
        )
        mk_event(
            client=clients[2],
            title="Корпоратив · Северный Ветер",
            starts=_aware(2026, 11, 7, 16),
            ends=_aware(2026, 11, 7, 22),
            status=Event.Status.BOOKED,
            cats=[corp],
            guests=90,
            banquet_total=Decimal("420000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("120000"),
            deposit_paid=_aware(2026, 10, 15).date(),
            amount_paid=Decimal("420000"),
            fully_paid=True,
            source=Event.Source.TELEGRAM,
            created_by=manager or owner,
            expenses=[
                (ExpenseLine.Kind.FOOD_MEAT, 90000, ""),
                (ExpenseLine.Kind.FOOD_OTHER, 25000, "Напитки"),
                (ExpenseLine.Kind.UNEXPECTED, 8000, "Доп. свет"),
            ],
            staff=[
                ("anna", 28000),
                ("daria", 28000),
                ("igor", 35000),
                ("marina", 30000),
                ("olga", 20000),
            ],
        )
        mk_event(
            client=clients[3],
            title="Свадьба Васильевых",
            starts=_aware(2026, 11, 8, 15),
            ends=_aware(2026, 11, 8, 23),
            status=Event.Status.BOOKED,
            cats=[wedding],
            guests=110,
            banquet_total=Decimal("650000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("200000"),
            deposit_paid=_aware(2026, 9, 1).date(),
            amount_paid=Decimal("650000"),
            fully_paid=True,
            expenses=[
                (ExpenseLine.Kind.FOOD_MEAT, 140000, ""),
                (ExpenseLine.Kind.FOOD_SWEET, 45000, "Свадебный торт"),
                (ExpenseLine.Kind.FOOD_FRUIT, 20000, ""),
                (ExpenseLine.Kind.FOOD_GRAINS, 12000, ""),
            ],
            staff=[
                ("anna", 35000),
                ("daria", 35000),
                ("igor", 45000),
                ("marina", 40000),
                ("olga", 25000),
            ],
        )
        mk_event(
            client=clients[4],
            title="Бизнес-ужин",
            starts=_aware(2026, 11, 12, 19),
            ends=_aware(2026, 11, 12, 23),
            status=Event.Status.BOOKED,
            cats=[other],
            guests=28,
            avg_check=Decimal("5500"),
            deposit=Decimal("30000"),
            deposit_paid=_aware(2026, 11, 1).date(),
            amount_paid=Decimal("154000"),
            fully_paid=True,
            expenses=[(ExpenseLine.Kind.FOOD_MEAT, 42000, "")],
            staff=[("anna", 15000), ("igor", 18000)],
        )
        mk_event(
            client=clients[5],
            title="Отменённый корпоратив",
            starts=_aware(2026, 11, 14, 18),
            ends=_aware(2026, 11, 14, 23),
            status=Event.Status.CANCELLED,
            cats=[corp],
            guests=60,
            banquet_total=Decimal("300000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            notes="Клиент перенёс на январь",
        )
        mk_event(
            client=clients[6],
            title="День рождения · Фёдорова",
            starts=_aware(2026, 11, 15, 17),
            ends=_aware(2026, 11, 15, 22),
            status=Event.Status.BOOKED,
            cats=[birthday],
            guests=35,
            avg_check=Decimal("3800"),
            deposit=Decimal("35000"),
            deposit_paid=_aware(2026, 11, 5).date(),
            amount_paid=Decimal("133000"),
            fully_paid=True,
            expenses=[
                (ExpenseLine.Kind.FOOD_MEAT, 28000, ""),
                (ExpenseLine.Kind.FOOD_SWEET, 9000, ""),
            ],
            staff=[("daria", 16000), ("marina", 20000)],
        )
        mk_event(
            client=clients[7],
            title="Годовщина свадьбы",
            starts=_aware(2026, 11, 18, 18),
            ends=_aware(2026, 11, 18, 23),
            status=Event.Status.BOOKED,
            cats=[other],
            guests=40,
            avg_check=Decimal("4200"),
            deposit=Decimal("50000"),
            deposit_paid=_aware(2026, 11, 8).date(),
            amount_paid=Decimal("168000"),
            fully_paid=True,
            expenses=[(ExpenseLine.Kind.FOOD_MEAT, 35000, "")],
            staff=[("anna", 18000), ("igor", 22000)],
        )
        # Upcoming late November
        mk_event(
            client=clients[8],
            title="Свадьба Беловых",
            starts=_aware(2026, 11, 22, 15),
            ends=_aware(2026, 11, 22, 23),
            status=Event.Status.BOOKED,
            cats=[wedding],
            guests=95,
            banquet_total=Decimal("580000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("180000"),
            deposit_paid=_aware(2026, 10, 1).date(),
            amount_paid=Decimal("180000"),
            fully_paid=False,
            expenses=[(ExpenseLine.Kind.FOOD_MEAT, 50000, "Предоплата кухни")],
            staff=[("olga", 10000)],
        )
        mk_event(
            client=clients[9],
            title="Корпоратив · Горизонт",
            starts=_aware(2026, 11, 25, 17),
            ends=_aware(2026, 11, 25, 23),
            status=Event.Status.HOLD,
            cats=[corp],
            guests=75,
            banquet_total=Decimal("360000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("50000"),
            hold_expires=_aware(2026, 11, 24, 12),
            created_by=manager or owner,
            notes="Ждём подтверждение меню",
        )
        mk_event(
            client=clients[10],
            title="Черновик · ДР Григорьев",
            starts=_aware(2026, 11, 28, 18),
            ends=_aware(2026, 11, 28, 23),
            status=Event.Status.DRAFT,
            cats=[birthday],
            guests=30,
            avg_check=Decimal("3000"),
            notes="Уточнить число гостей",
        )
        mk_event(
            client=clients[11],
            title="Банкет · Лебедева",
            starts=_aware(2026, 11, 29, 16),
            ends=_aware(2026, 11, 29, 22),
            status=Event.Status.BOOKED,
            cats=[birthday],
            guests=55,
            avg_check=Decimal("4100"),
            deposit=Decimal("60000"),
            deposit_paid=_aware(2026, 11, 10).date(),
            amount_paid=Decimal("60000"),
            fully_paid=False,
        )

        # ——— December 2026 — New Year corporates + weekdays ———
        mk_event(
            client=clients[12],
            title="НГ корпоратив · ТехноПарк",
            starts=_aware(2026, 12, 4, 18),
            ends=_aware(2026, 12, 5, 1),
            status=Event.Status.BOOKED,
            cats=[corp],
            guests=120,
            banquet_total=Decimal("780000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("250000"),
            deposit_paid=_aware(2026, 11, 1).date(),
            amount_paid=Decimal("250000"),
            fully_paid=False,
            source=Event.Source.TELEGRAM,
            expenses=[(ExpenseLine.Kind.FOOD_OTHER, 40000, "Декор НГ")],
            staff=[("olga", 15000)],
        )
        mk_event(
            client=clients[5],
            title="НГ корпоратив · Альфа-Трейд",
            starts=_aware(2026, 12, 5, 17),
            ends=_aware(2026, 12, 6, 0),
            status=Event.Status.BOOKED,
            cats=[corp],
            guests=85,
            banquet_total=Decimal("520000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("150000"),
            deposit_paid=_aware(2026, 11, 5).date(),
            amount_paid=Decimal("150000"),
            fully_paid=False,
        )
        mk_event(
            client=clients[13],
            title="Выпускной колледжа",
            starts=_aware(2026, 12, 10, 16),
            ends=_aware(2026, 12, 10, 22),
            status=Event.Status.HOLD,
            cats=[other],
            guests=80,
            avg_check=Decimal("2800"),
            hold_expires=_aware(2026, 12, 8, 18),
            created_by=manager or owner,
        )
        mk_event(
            client=clients[14],
            title="День рождения · Жуков",
            starts=_aware(2026, 12, 12, 18),
            ends=_aware(2026, 12, 12, 23),
            status=Event.Status.BOOKED,
            cats=[birthday],
            guests=40,
            avg_check=Decimal("3600"),
            deposit=Decimal("40000"),
            deposit_paid=_aware(2026, 11, 20).date(),
            amount_paid=Decimal("40000"),
            fully_paid=False,
        )
        mk_event(
            client=clients[15],
            title="НГ корпоратив · Квант",
            starts=_aware(2026, 12, 18, 18),
            ends=_aware(2026, 12, 19, 1),
            status=Event.Status.BOOKED,
            cats=[corp],
            guests=100,
            banquet_total=Decimal("640000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("200000"),
            deposit_paid=_aware(2026, 11, 12).date(),
            amount_paid=Decimal("200000"),
            fully_paid=False,
            expenses=[(ExpenseLine.Kind.FOOD_MEAT, 30000, "Закупка авансом")],
        )
        mk_event(
            client=clients[16],
            title="Семейный ужин",
            starts=_aware(2026, 12, 20, 15),
            ends=_aware(2026, 12, 20, 20),
            status=Event.Status.DRAFT,
            cats=[other],
            guests=20,
            avg_check=Decimal("4500"),
        )
        mk_event(
            client=clients[2],
            title="НГ корпоратив · Северный Ветер",
            starts=_aware(2026, 12, 25, 17),
            ends=_aware(2026, 12, 26, 0),
            status=Event.Status.BOOKED,
            cats=[corp],
            guests=110,
            banquet_total=Decimal("700000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("220000"),
            deposit_paid=_aware(2026, 11, 15).date(),
            amount_paid=Decimal("220000"),
            fully_paid=False,
            created_by=manager or owner,
        )
        mk_event(
            client=clients[17],
            title="Новогодний банкет · Панов",
            starts=_aware(2026, 12, 27, 18),
            ends=_aware(2026, 12, 28, 1),
            status=Event.Status.HOLD,
            cats=[birthday],
            guests=50,
            banquet_total=Decimal("310000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("70000"),
            hold_expires=_aware(2026, 12, 26, 12),
        )
        mk_event(
            client=clients[0],
            title="Камерный НГ · Морозов",
            starts=_aware(2026, 12, 31, 20),
            ends=_aware(2027, 1, 1, 3),
            status=Event.Status.BOOKED,
            cats=[other],
            guests=35,
            banquet_total=Decimal("450000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("150000"),
            deposit_paid=_aware(2026, 11, 18).date(),
            amount_paid=Decimal("150000"),
            fully_paid=False,
            notes="Фейерверк во дворе — согласовать",
            expenses=[(ExpenseLine.Kind.UNEXPECTED, 25000, "Фейерверк")],
            staff=[("anna", 20000), ("daria", 20000), ("igor", 25000), ("olga", 20000)],
        )

        # Weekday lunch-style bookings Dec
        mk_event(
            client=clients[3],
            title="Деловой обед",
            starts=_aware(2026, 12, 9, 13),
            ends=_aware(2026, 12, 9, 16),
            status=Event.Status.BOOKED,
            cats=[other],
            guests=18,
            avg_check=Decimal("2800"),
            deposit=Decimal("15000"),
            deposit_paid=_aware(2026, 12, 1).date(),
            amount_paid=Decimal("50400"),
            fully_paid=True,
            staff=[("anna", 8000)],
        )
        mk_event(
            client=clients[9],
            title="Презентация продукта",
            starts=_aware(2026, 12, 16, 14),
            ends=_aware(2026, 12, 16, 18),
            status=Event.Status.BOOKED,
            cats=[corp],
            guests=45,
            banquet_total=Decimal("180000"),
            revenue_mode=Event.RevenueMode.BANQUET_TOTAL,
            deposit=Decimal("50000"),
            deposit_paid=_aware(2026, 12, 2).date(),
            amount_paid=Decimal("50000"),
            fully_paid=False,
        )
