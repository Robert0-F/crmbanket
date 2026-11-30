from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class StaffRole(models.Model):
    """Legacy справочник ролей (MVP seed). Зарплаты на событии — через Employee + EventStaffPayment."""

    code = models.SlugField("Код", unique=True, max_length=64)
    name_ru = models.CharField("Название", max_length=128)
    is_active = models.BooleanField("Активна", default=True)
    sort_order = models.PositiveIntegerField("Порядок", default=0)

    class Meta:
        ordering = ["sort_order", "code"]
        verbose_name = "Роль персонала"
        verbose_name_plural = "Роли персонала"

    def __str__(self) -> str:
        return self.name_ru


class Employee(models.Model):
    class Role(models.TextChoices):
        COOK = "cook", "Повар"
        WAITER = "waiter", "Официант"
        MANAGER = "manager", "Менеджер"

    name = models.CharField("Имя", max_length=255)
    role = models.CharField("Роль", max_length=16, choices=Role.choices)
    phone = models.CharField("Телефон", max_length=32, blank=True, null=True)
    birth_date = models.DateField("Дата рождения", blank=True, null=True)
    notes = models.TextField("Заметки", blank=True, default="")
    is_active = models.BooleanField("Активен", default=True)
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"

    def __str__(self) -> str:
        return f"{self.name} ({self.get_role_display()})"


class Category(models.Model):
    class Kind(models.TextChoices):
        EVENT_TYPE = "event_type", "Тип события"
        EXPENSE_GROUP = "expense_group", "Группа расходов"
        OTHER = "other", "Прочее"

    code = models.SlugField("Код", unique=True, max_length=64)
    name_ru = models.CharField("Название", max_length=128)
    kind = models.CharField("Тип", max_length=32, choices=Kind.choices)

    class Meta:
        ordering = ["kind", "code"]
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self) -> str:
        return self.name_ru


class Client(models.Model):
    full_name = models.CharField("ФИО", max_length=255)
    phone = models.CharField("Телефон", max_length=32, blank=True, null=True, db_index=True)
    telegram_username = models.CharField(
        "Telegram", max_length=128, blank=True, null=True
    )
    notes = models.TextField("Заметки", blank=True, default="")
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Клиент"
        verbose_name_plural = "Клиенты"

    def __str__(self) -> str:
        return f"{self.full_name} ({self.phone or 'без телефона'})"

    def save(self, *args, **kwargs):
        from crm.services.phone import normalize_phone

        if self.phone:
            self.phone = normalize_phone(self.phone)
        super().save(*args, **kwargs)


class Event(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Черновик"
        HOLD = "hold", "Бронь"
        BOOKED = "booked", "Подтверждено"
        CANCELLED = "cancelled", "Отменено"

    class RevenueMode(models.TextChoices):
        BANQUET_TOTAL = "banquet_total", "Фикс. сумма банкета"
        AVG_CHECK = "avg_check", "Средний чек × гости"

    class Source(models.TextChoices):
        MANUAL = "manual", "Вручную"
        TELEGRAM = "telegram", "Telegram"

    client = models.ForeignKey(
        Client, on_delete=models.PROTECT, related_name="events", verbose_name="Клиент"
    )
    title = models.CharField("Название", max_length=255, blank=True, null=True)
    starts_at = models.DateTimeField("Начало")
    ends_at = models.DateTimeField("Окончание")
    status = models.CharField(
        "Статус", max_length=16, choices=Status.choices, default=Status.DRAFT
    )
    hold_expires_at = models.DateTimeField(
        "Бронь до",
        blank=True,
        null=True,
        help_text="Дедлайн hold/брони (alias plan: hold_until).",
    )
    hold_released_reason = models.CharField(
        "Причина снятия брони", max_length=255, blank=True, default=""
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_events",
        verbose_name="Создал",
    )
    guests = models.PositiveIntegerField("Гости", blank=True, null=True)
    avg_check = models.DecimalField(
        "Средний чек", max_digits=12, decimal_places=2, blank=True, null=True
    )
    banquet_total = models.DecimalField(
        "Полная стоимость банкета", max_digits=12, decimal_places=2, blank=True, null=True
    )
    deposit_amount = models.DecimalField(
        "Предоплата", max_digits=12, decimal_places=2, blank=True, null=True, default=None
    )
    deposit_paid_at = models.DateField(
        "Дата внесения предоплаты", blank=True, null=True
    )
    amount_paid = models.DecimalField(
        "Оплачено всего",
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        default=None,
        help_text="Сколько внесено всего, включая предоплату",
    )
    is_fully_paid = models.BooleanField("Полностью оплачено", default=False)
    revenue_mode = models.CharField(
        "Режим выручки",
        max_length=16,
        choices=RevenueMode.choices,
        default=RevenueMode.AVG_CHECK,
    )
    source = models.CharField(
        "Источник", max_length=16, choices=Source.choices, default=Source.MANUAL
    )
    telegram_chat_id = models.CharField(max_length=64, blank=True, null=True)
    telegram_message_id = models.CharField(max_length=64, blank=True, null=True)
    notes = models.TextField("Заметки", blank=True, default="")
    categories = models.ManyToManyField(
        Category, blank=True, related_name="events", verbose_name="Категории"
    )
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        ordering = ["starts_at"]
        verbose_name = "Мероприятие"
        verbose_name_plural = "Мероприятия"

    def __str__(self) -> str:
        return f"#{self.pk or '?'} {self.title or self.client.full_name}"

    @property
    def revenue(self) -> Decimal:
        if self.revenue_mode == self.RevenueMode.BANQUET_TOTAL:
            return Decimal(self.banquet_total) if self.banquet_total is not None else Decimal("0")
        if self.avg_check is not None and self.guests is not None:
            return Decimal(self.avg_check) * Decimal(self.guests)
        return Decimal("0")

    @property
    def expenses_total(self) -> Decimal:
        total = self.expense_lines.aggregate(s=Sum("amount"))["s"]
        return total if total is not None else Decimal("0")

    @property
    def staff_payments_total(self) -> Decimal:
        total = self.staff_payments.aggregate(s=Sum("amount"))["s"]
        return total if total is not None else Decimal("0")

    @property
    def profit(self) -> Decimal:
        return self.revenue - self.expenses_total - self.staff_payments_total

    @property
    def is_busy_on_calendar(self) -> bool:
        return self.status in (self.Status.BOOKED, self.Status.HOLD)

    def has_deposit_paid(self) -> bool:
        """Deposit considered paid → expire_holds must not auto-release."""
        if self.deposit_paid_at is not None:
            return True
        if self.deposit_amount is not None and self.deposit_amount > 0:
            paid = self.amount_paid if self.amount_paid is not None else Decimal("0")
            return Decimal(paid) >= Decimal(self.deposit_amount)
        return False

    def sync_fully_paid(self) -> None:
        """Если amount_paid задан и есть целевая сумма — выставить is_fully_paid."""
        paid = self.amount_paid
        if paid is None:
            return
        target = self.revenue
        if target > 0:
            self.is_fully_paid = Decimal(paid) >= target


class ExpenseLine(models.Model):
    class Kind(models.TextChoices):
        FOOD_MEAT = "food_meat", "Еда: мясо"
        FOOD_FRUIT = "food_fruit", "Еда: фрукты"
        FOOD_VEG = "food_veg", "Еда: овощи"
        FOOD_SWEET = "food_sweet", "Еда: сладкое"
        FOOD_GRAINS = "food_grains", "Еда: крупы"
        FOOD_OTHER = "food_other", "Еда: другое"
        UNEXPECTED = "unexpected", "Непредвиденные"

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="expense_lines",
        verbose_name="Мероприятие",
    )
    kind = models.CharField("Тип", max_length=32, choices=Kind.choices)
    amount = models.DecimalField("Сумма", max_digits=12, decimal_places=2)
    comment = models.CharField("Комментарий", max_length=500, blank=True, default="")
    staff_role = models.ForeignKey(
        StaffRole,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expense_lines",
        verbose_name="Роль",
    )
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Статья расхода"
        verbose_name_plural = "Статьи расходов"

    def __str__(self) -> str:
        return f"{self.get_kind_display()}: {self.amount}"


class EventStaffPayment(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="staff_payments",
        verbose_name="Мероприятие",
    )
    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="event_payments",
        verbose_name="Сотрудник",
    )
    amount = models.DecimalField("Сумма", max_digits=12, decimal_places=2)
    comment = models.CharField("Комментарий", max_length=500, blank=True, default="")
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Выплата сотруднику"
        verbose_name_plural = "Выплаты сотрудникам"
        unique_together = [("event", "employee")]

    def __str__(self) -> str:
        return f"{self.employee}: {self.amount}"


class MonthlyHallRent(models.Model):
    year = models.PositiveIntegerField("Год")
    month = models.PositiveIntegerField("Месяц")
    amount = models.DecimalField("Аренда зала", max_digits=12, decimal_places=2)
    utilities_amount = models.DecimalField(
        "Коммунальные услуги",
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
    )
    comment = models.CharField("Комментарий", max_length=500, blank=True, default="")
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        ordering = ["-year", "-month"]
        verbose_name = "Аренда зала (месяц)"
        verbose_name_plural = "Аренда зала (по месяцам)"
        constraints = [
            models.UniqueConstraint(
                fields=["year", "month"], name="uniq_monthly_hall_rent_year_month"
            ),
            models.CheckConstraint(
                check=models.Q(month__gte=1, month__lte=12),
                name="monthly_hall_rent_month_range",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.month:02d}.{self.year}: {self.amount}"

    def clean(self):
        if self.month is not None and not (1 <= int(self.month) <= 12):
            raise ValidationError({"month": "Месяц должен быть от 1 до 12."})
        if self.amount is not None and self.amount < 0:
            raise ValidationError({"amount": "Аренда не может быть отрицательной."})
        if self.utilities_amount is not None and self.utilities_amount < 0:
            raise ValidationError(
                {"utilities_amount": "Коммунальные не могут быть отрицательными."}
            )

    @property
    def fixed_total(self) -> Decimal:
        return Decimal(self.amount or 0) + Decimal(self.utilities_amount or 0)


class HallSettings(models.Model):
    """Singleton (pk=1): hold TTL and density thresholds. Owner-writable."""

    class HoldExpireTo(models.TextChoices):
        DRAFT = "draft", "Черновик"
        CANCELLED = "cancelled", "Отменён"

    default_hold_hours = models.PositiveIntegerField(
        "Холд по умолчанию (часы)", default=48
    )
    hold_expire_to = models.CharField(
        "Куда снимать просроченный холд",
        max_length=16,
        choices=HoldExpireTo.choices,
        default=HoldExpireTo.DRAFT,
    )
    max_events_per_day = models.PositiveIntegerField(
        "Макс. событий в день (плотность)", default=2
    )
    max_guests_per_day = models.PositiveIntegerField(
        "Макс. гостей в день (плотность)", default=120
    )
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        verbose_name = "Настройки зала"
        verbose_name_plural = "Настройки зала"

    def __str__(self) -> str:
        return "Настройки зала"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls) -> "HallSettings":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class EventLog(models.Model):
    """Append-only timeline note on an event (hold expire, etc.)."""

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="logs",
        verbose_name="Мероприятие",
    )
    at = models.DateTimeField("Когда", default=timezone.now, db_index=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="event_logs",
        verbose_name="Кто",
    )
    message = models.TextField("Сообщение")

    class Meta:
        ordering = ["-at"]
        verbose_name = "Запись ленты события"
        verbose_name_plural = "Лента событий"

    def __str__(self) -> str:
        return f"#{self.event_id}: {self.message[:60]}"


class AvailabilityShare(models.Model):
    """Public free/busy share link (token, TTL, optional password)."""

    token = models.CharField("Токен", max_length=64, unique=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="availability_shares",
        verbose_name="Создал",
    )
    date_from = models.DateField("С")
    date_to = models.DateField("По")
    expires_at = models.DateTimeField("Истекает")
    password_hash = models.CharField(
        "Хеш пароля", max_length=128, blank=True, default=""
    )
    revoked_at = models.DateTimeField("Отозван", blank=True, null=True)
    created_at = models.DateTimeField("Создан", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Ссылка свободных дат"
        verbose_name_plural = "Ссылки свободных дат"

    def __str__(self) -> str:
        return f"{self.token} ({self.date_from}…{self.date_to})"

    @property
    def is_active(self) -> bool:
        if self.revoked_at is not None:
            return False
        return timezone.now() < self.expires_at

    def check_password(self, raw: str | None) -> bool:
        if not self.password_hash:
            return True
        from django.contrib.auth.hashers import check_password

        return check_password(raw or "", self.password_hash)


class SandboxSession(models.Model):
    """Ephemeral writable clone of the showcase SQLite DB (sales sandbox)."""

    token = models.CharField("Токен", max_length=64, unique=True, db_index=True)
    db_path = models.CharField("Путь к SQLite", max_length=512)
    auth_token = models.CharField(
        "Токен входа в песочницу", max_length=64, blank=True, default=""
    )
    expires_at = models.DateTimeField("Истекает")
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    wiped_at = models.DateTimeField("Удалён", blank=True, null=True)
    label = models.CharField("Метка", max_length=128, blank=True, default="")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Песочница"
        verbose_name_plural = "Песочницы"

    def __str__(self) -> str:
        return f"{self.token} (до {self.expires_at})"

    @property
    def is_active(self) -> bool:
        if self.wiped_at is not None:
            return False
        return timezone.now() < self.expires_at


class Scratchpad(models.Model):
    """Minimal server-persisted text scratchpad (public by obscure slug)."""

    slug = models.SlugField("Слаг", max_length=64, unique=True)
    content = models.TextField("Текст", blank=True, default="")
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "Блокнот"
        verbose_name_plural = "Блокноты"

    def __str__(self) -> str:
        return self.slug

