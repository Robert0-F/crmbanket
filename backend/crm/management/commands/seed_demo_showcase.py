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
            self.stdout.write("Найдены старые демо-события — заменяю витриной.")
            self._clear_transactional()

        counts = self._seed_showcase()
        self.stdout.write(
            self.style.SUCCESS(
                f"Витрина Nov/Dec 2026 готова: "
                f"{counts['events']} событий "
                f"(Nov {counts['nov']} / Dec {counts['dec']}), "
                f"{counts['clients']} клиентов, "
                f"{counts['employees']} сотрудников, "
                f"{counts['expenses']} расходов, "
                f"{counts['staff_payments']} выплат персоналу."
            )
        )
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

        cats = {
            "wedding": Category.objects.get(code="wedding"),
            "birthday": Category.objects.get(code="birthday"),
            "corp": Category.objects.get(code="corporate"),
            "other": Category.objects.get(code="other_event"),
        }

        employees = {
            "anna": Employee.objects.create(
                name="Анна Соколова", role=Employee.Role.WAITER, phone="+79031110001"
            ),
            "daria": Employee.objects.create(
                name="Дарья Крылова", role=Employee.Role.WAITER, phone="+79031110002"
            ),
            "pavel": Employee.objects.create(
                name="Павел Еремин", role=Employee.Role.WAITER, phone="+79031110006"
            ),
            "igor": Employee.objects.create(
                name="Игорь Белов", role=Employee.Role.COOK, phone="+79031110003"
            ),
            "marina": Employee.objects.create(
                name="Марина Орлова", role=Employee.Role.COOK, phone="+79031110004"
            ),
            "sergey": Employee.objects.create(
                name="Сергей Кулагин", role=Employee.Role.COOK, phone="+79031110007"
            ),
            "olga": Employee.objects.create(
                name="Ольга Смирнова",
                role=Employee.Role.MANAGER,
                phone="+79031110005",
            ),
            "elena": Employee.objects.create(
                name="Елена Тихонова",
                role=Employee.Role.MANAGER,
                phone="+79031110008",
            ),
        }

        MonthlyHallRent.objects.update_or_create(
            year=2026,
            month=11,
            defaults={
                "amount": Decimal("145000"),
                "utilities_amount": Decimal("42000"),
                "comment": "Аренда зала · ноябрь",
            },
        )
        MonthlyHallRent.objects.update_or_create(
            year=2026,
            month=12,
            defaults={
                "amount": Decimal("155000"),
                "utilities_amount": Decimal("48000"),
                "comment": "Аренда зала · декабрь (+НГ)",
            },
        )

        clients_spec = [
            ("Алексей Морозов", "+79032001001", "VIP"),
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
            ("ООО Меридиан", "+79032001019", "НГ банкет"),
            ("Оксана Шилова", "+79032001020", ""),
            ("Игорь Лапин", "+79032001021", ""),
            ("ООО Вектор+", "+79032001022", ""),
            ("Анна Котова", "+79032001023", ""),
            ("Максим Рябов", "+79032001024", ""),
            ("ООО Сириус", "+79032001025", ""),
            ("Вера Новикова", "+79032001026", ""),
            ("Артём Соловьёв", "+79032001027", ""),
            ("ООО Панорама", "+79032001028", ""),
        ]
        clients = [
            Client.objects.create(full_name=name, phone=phone, notes=notes)
            for name, phone, notes in clients_spec
        ]

        K = ExpenseLine.Kind
        S = Event.Status
        RM = Event.RevenueMode
        SRC = Event.Source

        def pack(*pairs):
            return list(pairs)

        def exps(*rows):
            return list(rows)

        # Compact event table: (client_idx, title, y,m,d, sh,eh, status, cat,
        # guests, revenue_mode, money, deposit, paid, fully, hold_y/m/d/h|None,
        # source_mgr, notes, expenses, staff)
        # money = avg_check OR banquet_total depending on revenue_mode
        specs = [
            # ——— November (past + weekends packed) ———
            (0, "День рождения · Морозов", 2026, 11, 1, 17, 23, S.BOOKED, "birthday", 50, RM.AVG_CHECK, "3200", "40000", "160000", True, None, False, "",
             exps((K.FOOD_MEAT, 38000, ""), (K.FOOD_SWEET, 12000, "Торт"), (K.FOOD_OTHER, 8000, "Напитки")),
             pack(("anna", 18000), ("igor", 22000), ("olga", 10000))),
            (1, "Юбилей 50 лет", 2026, 11, 5, 18, 23, S.BOOKED, "birthday", 70, RM.BANQUET_TOTAL, "280000", "80000", "280000", True, None, False, "",
             exps((K.FOOD_MEAT, 65000, ""), (K.FOOD_FRUIT, 15000, ""), (K.FOOD_VEG, 9000, "")),
             pack(("anna", 25000), ("daria", 20000), ("igor", 30000), ("olga", 15000))),
            (2, "Корпоратив · Северный Ветер", 2026, 11, 7, 16, 22, S.BOOKED, "corp", 100, RM.BANQUET_TOTAL, "420000", "120000", "420000", True, None, True, "",
             exps((K.FOOD_MEAT, 90000, ""), (K.FOOD_OTHER, 25000, "Напитки"), (K.UNEXPECTED, 8000, "Доп. свет")),
             pack(("anna", 28000), ("daria", 28000), ("igor", 35000), ("marina", 30000), ("olga", 20000))),
            (3, "Свадьба Васильевых", 2026, 11, 8, 15, 23, S.BOOKED, "wedding", 150, RM.BANQUET_TOTAL, "720000", "200000", "720000", True, None, False, "",
             exps((K.FOOD_MEAT, 140000, ""), (K.FOOD_SWEET, 45000, "Свадебный торт"), (K.FOOD_FRUIT, 20000, ""), (K.FOOD_GRAINS, 12000, ""), (K.FOOD_OTHER, 35000, "Декор")),
             pack(("anna", 35000), ("daria", 35000), ("pavel", 30000), ("igor", 45000), ("marina", 40000), ("olga", 25000))),
            (20, "Банкет · Лапин", 2026, 11, 8, 12, 15, S.BOOKED, "other", 40, RM.AVG_CHECK, "3500", "20000", "140000", True, None, False, "Дневной слот до свадьбы",
             exps((K.FOOD_MEAT, 28000, "")),
             pack(("pavel", 12000), ("sergey", 15000))),
            (4, "Бизнес-ужин", 2026, 11, 12, 19, 23, S.BOOKED, "other", 28, RM.AVG_CHECK, "5500", "30000", "154000", True, None, False, "",
             exps((K.FOOD_MEAT, 42000, ""), (K.FOOD_OTHER, 10000, "Вино")),
             pack(("anna", 15000), ("igor", 18000))),
            (5, "Отменённый корпоратив", 2026, 11, 14, 18, 23, S.CANCELLED, "corp", 60, RM.BANQUET_TOTAL, "300000", None, None, False, None, False, "Клиент перенёс на январь",
             None, None),
            (6, "День рождения · Фёдорова", 2026, 11, 15, 17, 22, S.BOOKED, "birthday", 60, RM.AVG_CHECK, "3800", "35000", "228000", True, None, False, "",
             exps((K.FOOD_MEAT, 28000, ""), (K.FOOD_SWEET, 9000, ""), (K.FOOD_FRUIT, 7000, "")),
             pack(("daria", 16000), ("marina", 20000), ("elena", 12000))),
            (23, "Свадьба · Рябов", 2026, 11, 15, 12, 16, S.BOOKED, "wedding", 50, RM.BANQUET_TOTAL, "260000", "70000", "260000", True, None, True, "Дневная церемония",
             exps((K.FOOD_MEAT, 55000, ""), (K.FOOD_OTHER, 18000, "Декор")),
             pack(("anna", 20000), ("pavel", 18000), ("igor", 25000), ("olga", 15000))),
            (7, "Годовщина свадьбы", 2026, 11, 18, 18, 23, S.BOOKED, "other", 40, RM.AVG_CHECK, "4200", "50000", "168000", True, None, False, "",
             exps((K.FOOD_MEAT, 35000, ""), (K.FOOD_SWEET, 8000, "")),
             pack(("anna", 18000), ("igor", 22000))),
            (21, "Корпоратив · Вектор+", 2026, 11, 20, 18, 23, S.BOOKED, "corp", 80, RM.BANQUET_TOTAL, "380000", "100000", "380000", True, None, True, "",
             exps((K.FOOD_MEAT, 70000, ""), (K.FOOD_OTHER, 22000, "Напитки"), (K.UNEXPECTED, 12000, "Аренда экрана")),
             pack(("anna", 25000), ("daria", 25000), ("igor", 32000), ("marina", 28000), ("elena", 18000))),
            (8, "Свадьба Беловых", 2026, 11, 21, 15, 23, S.BOOKED, "wedding", 120, RM.BANQUET_TOTAL, "650000", "180000", "400000", False, None, False, "",
             exps((K.FOOD_MEAT, 90000, "Предоплата кухни"), (K.FOOD_SWEET, 30000, ""), (K.FOOD_OTHER, 40000, "Декор и свет")),
             pack(("anna", 30000), ("daria", 30000), ("pavel", 28000), ("igor", 40000), ("marina", 35000), ("olga", 20000))),
            (22, "День рождения · Котова", 2026, 11, 22, 17, 22, S.BOOKED, "birthday", 55, RM.AVG_CHECK, "3600", "40000", "198000", True, None, False, "",
             exps((K.FOOD_MEAT, 32000, ""), (K.FOOD_SWEET, 11000, "Торт")),
             pack(("daria", 17000), ("sergey", 20000))),
            (9, "Корпоратив · Горизонт", 2026, 11, 25, 17, 23, S.HOLD, "corp", 75, RM.BANQUET_TOTAL, "360000", "50000", None, False, (2026, 11, 27, 12), True, "Ждём подтверждение меню",
             None, None),
            (24, "Банкет · Сириус", 2026, 11, 26, 18, 23, S.BOOKED, "corp", 90, RM.BANQUET_TOTAL, "440000", "110000", "220000", False, None, True, "",
             exps((K.FOOD_MEAT, 75000, ""), (K.FOOD_VEG, 12000, ""), (K.FOOD_OTHER, 20000, "Декор")),
             pack(("anna", 26000), ("daria", 26000), ("igor", 34000), ("marina", 30000), ("olga", 18000))),
            (10, "Черновик · ДР Григорьев", 2026, 11, 28, 18, 23, S.DRAFT, "birthday", 30, RM.AVG_CHECK, "3000", None, None, False, None, False, "Уточнить число гостей",
             None, None),
            (11, "Банкет · Лебедева", 2026, 11, 29, 16, 22, S.BOOKED, "birthday", 60, RM.AVG_CHECK, "4100", "60000", "120000", False, None, False, "",
             exps((K.FOOD_MEAT, 40000, ""), (K.FOOD_FRUIT, 9000, "")),
             pack(("anna", 18000), ("marina", 22000), ("elena", 12000))),
            # ——— December — NY corporates + weekends ———
            (12, "НГ корпоратив · ТехноПарк", 2026, 12, 4, 18, 1, S.BOOKED, "corp", 150, RM.BANQUET_TOTAL, "820000", "250000", "250000", False, None, True, "ends next day",
             exps((K.FOOD_MEAT, 120000, ""), (K.FOOD_OTHER, 55000, "Декор НГ"), (K.FOOD_SWEET, 25000, ""), (K.UNEXPECTED, 15000, "DJ")),
             pack(("anna", 32000), ("daria", 32000), ("pavel", 28000), ("igor", 42000), ("marina", 38000), ("sergey", 35000), ("olga", 22000))),
            (5, "НГ корпоратив · Альфа-Трейд", 2026, 12, 5, 17, 0, S.BOOKED, "corp", 100, RM.BANQUET_TOTAL, "560000", "150000", "150000", False, None, False, "ends next day",
             exps((K.FOOD_MEAT, 85000, ""), (K.FOOD_OTHER, 40000, "Декор НГ"), (K.FOOD_FRUIT, 12000, "")),
             pack(("anna", 28000), ("daria", 28000), ("igor", 36000), ("marina", 32000), ("elena", 18000))),
            (25, "Свадьба · Новикова", 2026, 12, 6, 15, 23, S.BOOKED, "wedding", 110, RM.BANQUET_TOTAL, "680000", "200000", "350000", False, None, False, "",
             exps((K.FOOD_MEAT, 110000, ""), (K.FOOD_SWEET, 42000, "Торт"), (K.FOOD_OTHER, 38000, "Декор"), (K.FOOD_VEG, 14000, "")),
             pack(("anna", 34000), ("daria", 34000), ("pavel", 30000), ("igor", 44000), ("marina", 40000), ("olga", 24000))),
            (4, "Деловой обед", 2026, 12, 9, 13, 16, S.BOOKED, "other", 24, RM.AVG_CHECK, "2800", "15000", "67200", True, None, False, "",
             exps((K.FOOD_MEAT, 18000, "")),
             pack(("anna", 8000), ("sergey", 10000))),
            (13, "Выпускной колледжа", 2026, 12, 10, 16, 22, S.HOLD, "other", 80, RM.AVG_CHECK, "2800", None, None, False, (2026, 12, 8, 18), True, "",
             None, None),
            (26, "Корпоратив · Панорама", 2026, 12, 11, 18, 23, S.BOOKED, "corp", 95, RM.BANQUET_TOTAL, "490000", "130000", "130000", False, None, True, "",
             exps((K.FOOD_MEAT, 78000, ""), (K.FOOD_OTHER, 28000, "Напитки"), (K.FOOD_OTHER, 22000, "Декор")),
             pack(("anna", 27000), ("daria", 27000), ("igor", 35000), ("marina", 31000), ("olga", 18000))),
            (14, "День рождения · Жуков", 2026, 12, 12, 18, 23, S.BOOKED, "birthday", 50, RM.AVG_CHECK, "3600", "40000", "90000", False, None, False, "",
             exps((K.FOOD_MEAT, 30000, ""), (K.FOOD_SWEET, 10000, "")),
             pack(("daria", 16000), ("igor", 20000))),
            (19, "НГ корпоратив · Меридиан", 2026, 12, 12, 12, 16, S.BOOKED, "corp", 60, RM.BANQUET_TOTAL, "240000", "60000", "240000", True, None, True, "Дневной слот",
             exps((K.FOOD_MEAT, 45000, ""), (K.FOOD_OTHER, 15000, "")),
             pack(("pavel", 15000), ("sergey", 18000), ("elena", 12000))),
            (27, "Банкет · Соловьёв", 2026, 12, 13, 17, 22, S.BOOKED, "birthday", 45, RM.AVG_CHECK, "4000", "35000", "90000", False, None, False, "",
             exps((K.FOOD_MEAT, 28000, ""), (K.FOOD_FRUIT, 8000, "")),
             pack(("anna", 15000), ("marina", 18000))),
            (9, "Презентация продукта", 2026, 12, 16, 14, 18, S.BOOKED, "corp", 50, RM.BANQUET_TOTAL, "180000", "50000", "50000", False, None, False, "",
             exps((K.FOOD_OTHER, 20000, "Фуршет"), (K.UNEXPECTED, 8000, "Проектор")),
             pack(("anna", 12000), ("olga", 10000))),
            (15, "НГ корпоратив · Квант", 2026, 12, 18, 18, 1, S.BOOKED, "corp", 100, RM.BANQUET_TOTAL, "640000", "200000", "200000", False, None, False, "ends next day",
             exps((K.FOOD_MEAT, 95000, ""), (K.FOOD_OTHER, 45000, "Декор НГ"), (K.FOOD_SWEET, 18000, "")),
             pack(("anna", 30000), ("daria", 30000), ("pavel", 26000), ("igor", 40000), ("marina", 36000), ("olga", 20000))),
            (18, "НГ корпоратив · Меридиан вечер", 2026, 12, 19, 18, 1, S.BOOKED, "corp", 150, RM.BANQUET_TOTAL, "900000", "300000", "300000", False, None, True, "ends next day",
             exps((K.FOOD_MEAT, 150000, ""), (K.FOOD_OTHER, 70000, "Декор НГ"), (K.FOOD_SWEET, 30000, ""), (K.FOOD_FRUIT, 18000, ""), (K.UNEXPECTED, 20000, "Шоу")),
             pack(("anna", 35000), ("daria", 35000), ("pavel", 32000), ("igor", 48000), ("marina", 42000), ("sergey", 40000), ("olga", 25000), ("elena", 20000))),
            (16, "Семейный ужин", 2026, 12, 20, 15, 20, S.DRAFT, "other", 20, RM.AVG_CHECK, "4500", None, None, False, None, False, "",
             None, None),
            (1, "День рождения · Кузнецова", 2026, 12, 20, 18, 23, S.HOLD, "birthday", 55, RM.AVG_CHECK, "3900", "30000", None, False, (2026, 12, 19, 12), False, "",
             None, None),
            (0, "Камерный ужин · Морозов", 2026, 12, 23, 19, 23, S.BOOKED, "other", 22, RM.AVG_CHECK, "6000", "40000", "132000", True, None, False, "",
             exps((K.FOOD_MEAT, 35000, ""), (K.FOOD_OTHER, 12000, "Вино")),
             pack(("anna", 14000), ("igor", 18000))),
            (2, "НГ корпоратив · Северный Ветер", 2026, 12, 25, 17, 0, S.BOOKED, "corp", 120, RM.BANQUET_TOTAL, "740000", "220000", "220000", False, None, True, "ends next day",
             exps((K.FOOD_MEAT, 110000, ""), (K.FOOD_OTHER, 50000, "Декор НГ"), (K.FOOD_SWEET, 22000, "")),
             pack(("anna", 32000), ("daria", 32000), ("pavel", 28000), ("igor", 42000), ("marina", 38000), ("olga", 22000))),
            (7, "Семейный НГ · Орлов", 2026, 12, 26, 16, 22, S.BOOKED, "birthday", 60, RM.BANQUET_TOTAL, "320000", "80000", "160000", False, None, False, "",
             exps((K.FOOD_MEAT, 55000, ""), (K.FOOD_SWEET, 15000, ""), (K.FOOD_OTHER, 18000, "Декор")),
             pack(("daria", 20000), ("igor", 25000), ("elena", 15000))),
            (17, "Новогодний банкет · Панов", 2026, 12, 27, 18, 1, S.HOLD, "birthday", 50, RM.BANQUET_TOTAL, "310000", "70000", None, False, (2026, 12, 26, 12), False, "ends next day",
             None, None),
            (8, "НГ встреча выпускников", 2026, 12, 28, 17, 23, S.BOOKED, "other", 80, RM.BANQUET_TOTAL, "400000", "100000", "100000", False, None, True, "",
             exps((K.FOOD_MEAT, 70000, ""), (K.FOOD_OTHER, 25000, "Декор"), (K.FOOD_SWEET, 12000, "")),
             pack(("anna", 24000), ("daria", 24000), ("igor", 30000), ("marina", 28000), ("olga", 16000))),
            (3, "Предновогодний банкет", 2026, 12, 29, 18, 23, S.BOOKED, "other", 70, RM.AVG_CHECK, "4500", "90000", "180000", False, None, False, "",
             exps((K.FOOD_MEAT, 50000, ""), (K.FOOD_OTHER, 20000, "Декор НГ")),
             pack(("anna", 22000), ("pavel", 20000), ("sergey", 24000), ("elena", 14000))),
            (6, "Отмена · НГ Фёдорова", 2026, 12, 30, 18, 23, S.CANCELLED, "birthday", 40, RM.AVG_CHECK, "3800", None, None, False, None, False, "Уехали на курорт",
             None, None),
            (0, "Камерный НГ · Морозов", 2026, 12, 31, 20, 3, S.BOOKED, "other", 50, RM.BANQUET_TOTAL, "480000", "150000", "150000", False, None, False, "Фейерверк во дворе — согласовать; ends next year",
             exps((K.UNEXPECTED, 25000, "Фейерверк"), (K.FOOD_MEAT, 60000, ""), (K.FOOD_OTHER, 30000, "Шампанское"), (K.FOOD_SWEET, 15000, "")),
             pack(("anna", 25000), ("daria", 25000), ("pavel", 22000), ("igor", 32000), ("marina", 28000), ("olga", 22000))),
        ]

        expense_count = 0
        staff_count = 0
        nov = 0
        dec = 0

        for (
            ci,
            title,
            y,
            m,
            d,
            sh,
            eh,
            status,
            cat_key,
            guests,
            revenue_mode,
            money,
            deposit,
            paid,
            fully,
            hold,
            by_mgr,
            notes,
            expenses,
            staff,
        ) in specs:
            ends_day = d
            ends_month = m
            ends_year = y
            if eh < sh or "ends next day" in notes or "ends next year" in notes:
                # overnight: ends on next calendar day (or Jan 1 for Dec 31)
                if "ends next year" in notes:
                    ends_year, ends_month, ends_day = 2027, 1, 1
                elif m == 11 and d == 30:
                    ends_year, ends_month, ends_day = 2026, 12, 1
                elif m == 12 and d == 31:
                    ends_year, ends_month, ends_day = 2027, 1, 1
                else:
                    ends_day = d + 1
                    # simple month rollover for Dec overnight events that aren't NYE
                    if ends_day > 31:
                        ends_month = m + 1
                        ends_day = 1

            clean_notes = notes.replace("ends next day", "").replace("ends next year", "").strip()
            kwargs = {
                "avg_check": None,
                "banquet_total": None,
            }
            if revenue_mode == RM.AVG_CHECK:
                kwargs["avg_check"] = Decimal(money)
            else:
                kwargs["banquet_total"] = Decimal(money)

            hold_expires = None
            if hold:
                hold_expires = _aware(*hold)

            ev = Event.objects.create(
                client=clients[ci],
                title=title,
                starts_at=_aware(y, m, d, sh),
                ends_at=_aware(ends_year, ends_month, ends_day, eh if eh else 0),
                status=status,
                guests=guests,
                revenue_mode=revenue_mode,
                deposit_amount=Decimal(deposit) if deposit else None,
                deposit_paid_at=_aware(y, m, max(1, d - 10)).date() if deposit and status != S.HOLD else None,
                amount_paid=Decimal(paid) if paid else None,
                is_fully_paid=fully,
                hold_expires_at=hold_expires,
                source=SRC.TELEGRAM if by_mgr else SRC.MANUAL,
                notes=f"{clean_notes}\n{SHOWCASE_MARKER}".strip(),
                created_by=(manager or owner) if by_mgr else owner,
                **kwargs,
            )
            ev.categories.set([cats[cat_key]])

            for kind, amount, comment in expenses or []:
                ExpenseLine.objects.create(
                    event=ev, kind=kind, amount=Decimal(str(amount)), comment=comment or ""
                )
                expense_count += 1
            for emp_key, amount in staff or []:
                EventStaffPayment.objects.create(
                    event=ev,
                    employee=employees[emp_key],
                    amount=Decimal(str(amount)),
                )
                staff_count += 1

            if m == 11:
                nov += 1
            else:
                dec += 1

        return {
            "events": nov + dec,
            "nov": nov,
            "dec": dec,
            "clients": len(clients),
            "employees": len(employees),
            "expenses": expense_count,
            "staff_payments": staff_count,
        }
