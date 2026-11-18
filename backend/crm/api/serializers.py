from decimal import Decimal

from rest_framework import serializers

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
from crm.services.clients import upsert_client
from crm.services.events import EventValidationError, save_event
from crm.services.overlap import OverlapError
from crm.services.phone import normalize_phone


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
            raise serializers.ValidationError("Сумма не может быть отрицательной.")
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
    # Write: nested list replaces payouts. Read: injected in to_representation.
    staff_payments = EventStaffPaymentWriteSerializer(
        many=True, required=False, write_only=True
    )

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
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "revenue",
            "expenses_total",
            "staff_payments_total",
            "profit",
            "created_at",
            "updated_at",
            "client_detail",
            "expense_lines",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        include_expenses = self.context.get("include_expenses", False)
        if not include_expenses:
            self.fields.pop("expense_lines", None)
        if self.context.get("omit_staff_payments_input"):
            self.fields.pop("staff_payments", None)

    def validate_deposit_amount(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Предоплата не может быть отрицательной.")
        return value

    def validate_amount_paid(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Сумма оплаты не может быть отрицательной.")
        return value

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["categories"] = list(instance.categories.values_list("code", flat=True))
        if self.context.get("include_expenses", False):
            payments = instance.staff_payments.select_related("employee").all()
            data["staff_payments"] = EventStaffPaymentSerializer(payments, many=True).data
        return data

    def _apply_staff_payments(self, event, payments):
        if payments is None:
            return
        # Replace set when write payload provided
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
        event = Event(**validated_data)
        try:
            save_event(event, category_codes=[c.code for c in categories])
        except (OverlapError, EventValidationError):
            raise
        self._apply_staff_payments(event, staff_payments)
        return event

    def update(self, instance, validated_data):
        categories = validated_data.pop("categories", None)
        staff_payments = validated_data.pop("staff_payments", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        codes = [c.code for c in categories] if categories is not None else None
        try:
            save_event(instance, category_codes=codes)
        except (OverlapError, EventValidationError):
            raise
        self._apply_staff_payments(instance, staff_payments)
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
        fields = ("id", "title", "status", "starts_at", "ends_at", "client_name")


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
