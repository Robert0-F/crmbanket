from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from rest_framework import serializers

from accounts.models import UserProfile
from accounts.roles import get_user_role, is_owner, user_public_dict
from crm.models import (
    AvailabilityShare,
    Category,
    Client,
    Employee,
    Event,
    EventLog,
    EventStaffPayment,
    ExpenseLine,
    HallSettings,
    MonthlyHallRent,
    StaffRole,
)
from crm.services.clients import upsert_client
from crm.services.events import EventValidationError, save_event
from crm.services.holds import default_hold_expires_at
from crm.services.overlap import OverlapError
from crm.services.phone import normalize_phone

User = get_user_model()

# Fields stripped from manager event responses (P&L / hall money rollups).
MANAGER_EVENT_OMIT = frozenset(
    {
        "revenue",
        "expenses_total",
        "profit",
        "expense_lines",
    }
)


class StaffRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffRole
        fields = ("id", "code", "name_ru", "is_active", "sort_order")


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "code", "name_ru", "kind")


class EmployeeSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = Employee
        fields = (
            "id",
            "name",
            "role",
            "role_display",
            "phone",
            "birth_date",
            "notes",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "role_display", "created_at", "updated_at")

    def validate_phone(self, value):
        return normalize_phone(value) if value else value

    def validate_name(self, value):
        if not (value or "").strip():
            raise serializers.ValidationError("Укажите имя сотрудника.")
        return value.strip()


class EmployeeBriefSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = Employee
        fields = ("id", "name", "role", "role_display", "is_active")


class MonthlyHallRentSerializer(serializers.ModelSerializer):
    class Meta:
        model = MonthlyHallRent
        fields = (
            "id",
            "year",
            "month",
            "amount",
            "utilities_amount",
            "comment",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_month(self, value):
        if not (1 <= int(value) <= 12):
            raise serializers.ValidationError("Месяц должен быть от 1 до 12.")
        return value

    def validate_amount(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Аренда не может быть отрицательной.")
        return value

    def validate_utilities_amount(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError(
                "Коммунальные не могут быть отрицательными."
            )
        return value

    def validate(self, attrs):
        year = attrs.get("year", getattr(self.instance, "year", None))
        month = attrs.get("month", getattr(self.instance, "month", None))
        qs = MonthlyHallRent.objects.filter(year=year, month=month)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                {
                    "non_field_errors": [
                        f"Аренда за {month:02d}.{year} уже существует."
                    ]
                }
            )
        return attrs


class ClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = (
            "id",
            "full_name",
            "phone",
            "telegram_username",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_phone(self, value):
        return normalize_phone(value) if value else value


class ClientBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ("id", "full_name", "phone")


class ClientInlineSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=255)
    phone = serializers.CharField(
        max_length=32, required=False, allow_null=True, allow_blank=True
    )
    telegram_username = serializers.CharField(
        max_length=128, required=False, allow_null=True, allow_blank=True
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class ClientField(serializers.Field):
    """Accept client id or inline {full_name, phone, ...}."""

    def to_internal_value(self, data):
        if isinstance(data, int) or (isinstance(data, str) and str(data).isdigit()):
            try:
                return Client.objects.get(pk=int(data))
            except Client.DoesNotExist as exc:
                raise serializers.ValidationError("Клиент не найден.") from exc
        if isinstance(data, dict):
            inline = ClientInlineSerializer(data=data)
            inline.is_valid(raise_exception=True)
            return upsert_client(**inline.validated_data)
        raise serializers.ValidationError(
            "Укажите id клиента или объект {full_name, phone}."
        )

    def to_representation(self, value):
        if isinstance(value, Client):
            return value.pk
        return value


class ExpenseLineSerializer(serializers.ModelSerializer):
    staff_role_detail = StaffRoleSerializer(source="staff_role", read_only=True)

    class Meta:
        model = ExpenseLine
        fields = (
            "id",
            "event",
            "kind",
            "amount",
            "comment",
            "staff_role",
            "staff_role_detail",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at", "staff_role_detail")
        extra_kwargs = {"event": {"required": False}}

    def validate(self, attrs):
        kind = attrs.get("kind", getattr(self.instance, "kind", None))
        comment = attrs.get("comment", getattr(self.instance, "comment", ""))
        amount = attrs.get("amount", getattr(self.instance, "amount", None))

        if amount is not None and amount < 0:
            raise serializers.ValidationError(
                {"amount": ["Сумма не может быть отрицательной."]}
            )

        if kind and str(kind).startswith("salary_"):
            raise serializers.ValidationError(
                {
                    "kind": [
                        "Зарплата по роли больше не поддерживается. "
                        "Используйте выплаты сотрудникам (staff_payments)."
                    ]
                }
            )
        if kind == "rent":
            raise serializers.ValidationError(
                {
                    "kind": [
                        "Аренда зала больше не указывается на событии. "
                        "Используйте /api/hall-rents/ (помесячно)."
                    ]
                }
            )

        if kind == ExpenseLine.Kind.UNEXPECTED and len((comment or "").strip()) < 3:
            raise serializers.ValidationError(
                {
                    "comment": [
                        "Для непредвиденных расходов укажите комментарий (мин. 3 символа)."
                    ]
                }
            )
        return attrs


class EventStaffPaymentSerializer(serializers.ModelSerializer):
    employee_detail = EmployeeBriefSerializer(source="employee", read_only=True)

    class Meta:
        model = EventStaffPayment
        fields = (
            "id",
            "event",
            "employee",
            "employee_detail",
            "amount",
            "comment",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "employee_detail", "created_at", "updated_at")
        extra_kwargs = {"event": {"required": False}}

    def validate_amount(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Сумма не может быть отрицательной.")
        return value

    def validate(self, attrs):
        event = attrs.get("event") or getattr(self.instance, "event", None)
        employee = attrs.get("employee") or getattr(self.instance, "employee", None)
        if event and employee:
            qs = EventStaffPayment.objects.filter(event=event, employee=employee)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {
                        "employee": [
                            "Выплата этому сотруднику на событии уже есть. Измените существующую."
                        ]
                    }
                )
        return attrs


class EventStaffPaymentWriteSerializer(serializers.Serializer):
    """Inline write payload for nested staff_payments on Event create/update."""

    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects.all())
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))
    comment = serializers.CharField(required=False, allow_blank=True, default="")


class EventLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventLog
        fields = ("id", "at", "actor", "message")
        read_only_fields = fields


class EventSerializer(serializers.ModelSerializer):
    client = ClientField()
    client_detail = ClientBriefSerializer(source="client", read_only=True)
    revenue = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    expenses_total = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )
    staff_payments_total = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )
    profit = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    categories = serializers.SlugRelatedField(
        many=True,
        slug_field="code",
        queryset=Category.objects.all(),
        required=False,
    )
    expense_lines = ExpenseLineSerializer(many=True, read_only=True)
    staff_payments = EventStaffPaymentWriteSerializer(
        many=True, required=False, write_only=True
    )
    logs = EventLogSerializer(many=True, read_only=True)
    warnings = serializers.SerializerMethodField()
    created_by = serializers.PrimaryKeyRelatedField(read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = (
            "id",
            "client",
            "client_detail",
            "title",
            "starts_at",
            "ends_at",
            "status",
            "hold_expires_at",
            "hold_released_reason",
            "created_by",
            "created_by_name",
            "guests",
            "avg_check",
            "banquet_total",
            "deposit_amount",
            "deposit_paid_at",
            "amount_paid",
            "is_fully_paid",
            "revenue_mode",
            "revenue",
            "expenses_total",
            "staff_payments_total",
            "profit",
            "source",
            "notes",
            "categories",
            "expense_lines",
            "staff_payments",
            "logs",
            "warnings",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "revenue",
            "expenses_total",
            "staff_payments_total",
            "profit",
            "hold_released_reason",
            "created_by",
            "created_by_name",
            "created_at",
            "updated_at",
            "client_detail",
            "expense_lines",
            "logs",
            "warnings",
        )

    def get_created_by_name(self, obj) -> str | None:
        if not obj.created_by_id:
            return None
        return user_public_dict(obj.created_by)["full_name"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        include_expenses = self.context.get("include_expenses", False)
        if not include_expenses:
            self.fields.pop("expense_lines", None)
            self.fields.pop("logs", None)
        if self.context.get("omit_staff_payments_input"):
            self.fields.pop("staff_payments", None)
        # Manager-safe: strip P&L fields
        request = self.context.get("request")
        if request is not None and not is_owner(request.user):
            for key in MANAGER_EVENT_OMIT:
                self.fields.pop(key, None)

    def get_warnings(self, obj):
        return self.context.get("warnings") or getattr(obj, "_warnings", None) or []

    def validate_deposit_amount(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Предоплата не может быть отрицательной.")
        return value

    def validate_amount_paid(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Сумма оплаты не может быть отрицательной.")
        return value

    def validate_status(self, value):
        allowed = {c.value for c in Event.Status}
        if value not in allowed:
            raise serializers.ValidationError("Неизвестный статус.")
        return value

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["categories"] = list(instance.categories.values_list("code", flat=True))
        # Internal seed marker must never surface in client UI notes.
        notes = data.get("notes") or ""
        if "SHOWCASE_SEED" in notes:
            data["notes"] = "\n".join(
                line for line in notes.splitlines() if "SHOWCASE_SEED" not in line
            ).strip()
        if self.context.get("include_expenses", False):
            payments = instance.staff_payments.select_related("employee").all()
            data["staff_payments"] = EventStaffPaymentSerializer(payments, many=True).data
            if "logs" in self.fields:
                logs = instance.logs.all()[:50]
                data["logs"] = EventLogSerializer(logs, many=True).data
        # Always surface warnings key on write responses
        if "warnings" not in data:
            data["warnings"] = self.get_warnings(instance)
        request = self.context.get("request")
        if request is not None and not is_owner(request.user):
            for key in MANAGER_EVENT_OMIT:
                data.pop(key, None)
        return data

    def _apply_staff_payments(self, event, payments):
        if payments is None:
            return
        EventStaffPayment.objects.filter(event=event).delete()
        seen = set()
        for row in payments:
            emp_id = row["employee"].pk
            if emp_id in seen:
                raise serializers.ValidationError(
                    {
                        "staff_payments": [
                            "Сотрудник указан дважды. Одна выплата на сотрудника."
                        ]
                    }
                )
            seen.add(emp_id)
            EventStaffPayment.objects.create(
                event=event,
                employee=row["employee"],
                amount=row["amount"],
                comment=row.get("comment") or "",
            )

    def create(self, validated_data):
        categories = validated_data.pop("categories", [])
        staff_payments = validated_data.pop("staff_payments", None)
        if (
            validated_data.get("status") == Event.Status.HOLD
            and not validated_data.get("hold_expires_at")
        ):
            validated_data["hold_expires_at"] = default_hold_expires_at()
        event = Event(**validated_data)
        try:
            event, warnings = save_event(
                event, category_codes=[c.code for c in categories]
            )
        except (OverlapError, EventValidationError):
            raise
        self._apply_staff_payments(event, staff_payments)
        self.context["warnings"] = warnings
        event._warnings = warnings
        return event

    def update(self, instance, validated_data):
        categories = validated_data.pop("categories", None)
        staff_payments = validated_data.pop("staff_payments", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if (
            instance.status == Event.Status.HOLD
            and instance.hold_expires_at is None
        ):
            instance.hold_expires_at = default_hold_expires_at()
        codes = [c.code for c in categories] if categories is not None else None
        try:
            instance, warnings = save_event(instance, category_codes=codes)
        except (OverlapError, EventValidationError):
            raise
        self._apply_staff_payments(instance, staff_payments)
        self.context["warnings"] = warnings
        instance._warnings = warnings
        return instance


class EventListSerializer(EventSerializer):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("context", {})
        kwargs["context"] = {
            **kwargs["context"],
            "include_expenses": False,
            "omit_staff_payments_input": True,
        }
        super().__init__(*args, **kwargs)


class EventDetailSerializer(EventSerializer):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("context", {})
        kwargs["context"] = {
            **kwargs["context"],
            "include_expenses": True,
            "omit_staff_payments_input": True,
        }
        super().__init__(*args, **kwargs)


class CalendarEventBriefSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source="client.full_name", read_only=True)

    class Meta:
        model = Event
        fields = (
            "id",
            "title",
            "status",
            "starts_at",
            "ends_at",
            "client_name",
            "hold_expires_at",
            "guests",
        )


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class ManagerUserSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    username = serializers.CharField(max_length=150)
    full_name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False, default=True)
    role = serializers.CharField(read_only=True)
    password = serializers.CharField(write_only=True, required=False, min_length=6)

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        if not password:
            raise serializers.ValidationError(
                {"password": ["Укажите пароль при создании менеджера."]}
            )
        username = validated_data["username"].strip()
        if User.objects.filter(username=username).exists():
            raise serializers.ValidationError(
                {"username": ["Пользователь с таким логином уже есть."]}
            )
        user = User.objects.create_user(
            username=username,
            password=password,
            is_staff=False,
            is_superuser=False,
            is_active=validated_data.get("is_active", True),
        )
        UserProfile.objects.update_or_create(
            user=user,
            defaults={
                "role": UserProfile.Role.MANAGER,
                "full_name": (validated_data.get("full_name") or "").strip(),
            },
        )
        return user

    def update(self, instance, validated_data):
        # Managers CRUD: only is_active / full_name (not role, not username change required)
        if "is_active" in validated_data:
            instance.is_active = validated_data["is_active"]
            instance.save(update_fields=["is_active"])
            if not instance.is_active:
                from rest_framework.authtoken.models import Token

                Token.objects.filter(user=instance).delete()
        if "full_name" in validated_data:
            profile, _ = UserProfile.objects.get_or_create(
                user=instance,
                defaults={"role": UserProfile.Role.MANAGER},
            )
            profile.full_name = (validated_data.get("full_name") or "").strip()
            profile.role = UserProfile.Role.MANAGER
            profile.save(update_fields=["full_name", "role"])
        if "password" in validated_data and validated_data["password"]:
            instance.set_password(validated_data["password"])
            instance.save()
        return instance

    def to_representation(self, instance):
        profile = getattr(instance, "profile", None)
        if profile is None:
            try:
                profile = instance.profile
            except UserProfile.DoesNotExist:
                profile = None
        return {
            "id": instance.id,
            "username": instance.username,
            "full_name": (profile.full_name if profile else "") or "",
            "is_active": instance.is_active,
            "role": UserProfile.Role.MANAGER,
        }


class ResetPasswordSerializer(serializers.Serializer):
    password = serializers.CharField(min_length=6, write_only=True)


class HallSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = HallSettings
        fields = (
            "default_hold_hours",
            "hold_expire_to",
            "max_events_per_day",
            "max_guests_per_day",
            "updated_at",
        )
        read_only_fields = ("updated_at",)


class AvailabilityShareSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True, required=False, allow_blank=True, default=""
    )
    ttl_days = serializers.IntegerField(
        write_only=True, required=False, min_value=1, default=7
    )
    public_path = serializers.SerializerMethodField()
    has_password = serializers.SerializerMethodField()

    class Meta:
        model = AvailabilityShare
        fields = (
            "id",
            "token",
            "date_from",
            "date_to",
            "expires_at",
            "revoked_at",
            "created_at",
            "created_by",
            "password",
            "ttl_days",
            "public_path",
            "has_password",
        )
        read_only_fields = (
            "id",
            "token",
            "expires_at",
            "revoked_at",
            "created_at",
            "created_by",
            "public_path",
            "has_password",
        )

    def get_has_password(self, obj):
        return bool(obj.password_hash)

    def get_public_path(self, obj):
        return f"/api/public/availability/{obj.token}/"

    def validate(self, attrs):
        date_from = attrs.get("date_from")
        date_to = attrs.get("date_to")
        if date_from and date_to and date_to < date_from:
            raise serializers.ValidationError(
                {"date_to": ["Дата «по» не может быть раньше «с»."]}
            )
        return attrs

    def create(self, validated_data):
        import secrets

        password = validated_data.pop("password", "") or ""
        ttl_days = validated_data.pop("ttl_days", 7)
        request = self.context["request"]
        token = secrets.token_urlsafe(24)
        expires_at = timezone.now() + timedelta(days=ttl_days)
        share = AvailabilityShare(
            token=token,
            created_by=request.user,
            date_from=validated_data["date_from"],
            date_to=validated_data["date_to"],
            expires_at=expires_at,
            password_hash=make_password(password) if password else "",
        )
        share.save()
        return share
