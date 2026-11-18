from rest_framework import serializers

from crm.models import Category, Client, Event, ExpenseLine, StaffRole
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
        staff_role = attrs.get(
            "staff_role",
            getattr(self.instance, "staff_role", None) if self.instance else None,
        )
        amount = attrs.get("amount", getattr(self.instance, "amount", None))

        if amount is not None and amount < 0:
            raise serializers.ValidationError(
                {"amount": ["Сумма не может быть отрицательной."]}
            )

        if kind == ExpenseLine.Kind.UNEXPECTED and len((comment or "").strip()) < 3:
            raise serializers.ValidationError(
                {
                    "comment": [
                        "Для непредвиденных расходов укажите комментарий (мин. 3 символа)."
                    ]
                }
            )

        if kind and str(kind).startswith("salary_"):
            role_code = str(kind).removeprefix("salary_")
            if staff_role is None:
                role = StaffRole.objects.filter(code=role_code, is_active=True).first()
                if role is None:
                    raise serializers.ValidationError(
                        {
                            "staff_role": [
                                f"Роль «{role_code}» не найдена. Укажите staff_role."
                            ]
                        }
                    )
                attrs["staff_role"] = role
            elif staff_role.code != role_code:
                raise serializers.ValidationError(
                    {
                        "staff_role": [
                            f"staff_role.code должен быть «{role_code}» для kind={kind}."
                        ]
                    }
                )
        return attrs


class EventSerializer(serializers.ModelSerializer):
    client = ClientField()
    client_detail = ClientBriefSerializer(source="client", read_only=True)
    revenue = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    expenses_total = serializers.DecimalField(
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
            "revenue_mode",
            "revenue",
            "expenses_total",
            "profit",
            "source",
            "notes",
            "categories",
            "expense_lines",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "revenue",
            "expenses_total",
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

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["categories"] = list(instance.categories.values_list("code", flat=True))
        return data

    def create(self, validated_data):
        categories = validated_data.pop("categories", [])
        event = Event(**validated_data)
        try:
            save_event(event, category_codes=[c.code for c in categories])
        except (OverlapError, EventValidationError):
            raise
        return event

    def update(self, instance, validated_data):
        categories = validated_data.pop("categories", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        codes = [c.code for c in categories] if categories is not None else None
        try:
            save_event(instance, category_codes=codes)
        except (OverlapError, EventValidationError):
            raise
        return instance


class EventListSerializer(EventSerializer):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("context", {})
        kwargs["context"] = {**kwargs["context"], "include_expenses": False}
        super().__init__(*args, **kwargs)


class EventDetailSerializer(EventSerializer):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("context", {})
        kwargs["context"] = {**kwargs["context"], "include_expenses": True}
        super().__init__(*args, **kwargs)


class CalendarEventBriefSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source="client.full_name", read_only=True)

    class Meta:
        model = Event
        fields = ("id", "title", "status", "starts_at", "ends_at", "client_name")


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
