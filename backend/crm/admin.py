from django.contrib import admin

from .models import (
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
    Scratchpad,
    StaffRole,
)


@admin.register(StaffRole)
class StaffRoleAdmin(admin.ModelAdmin):
    list_display = ("code", "name_ru", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("name", "role", "phone", "is_active", "birth_date")
    list_filter = ("role", "is_active")
    search_fields = ("name", "phone")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("code", "name_ru", "kind")
    list_filter = ("kind",)


class ExpenseLineInline(admin.TabularInline):
    model = ExpenseLine
    extra = 0


class EventStaffPaymentInline(admin.TabularInline):
    model = EventStaffPayment
    extra = 0


class EventLogInline(admin.TabularInline):
    model = EventLog
    extra = 0
    readonly_fields = ("at", "actor", "message")
    can_delete = False


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "telegram_username", "created_at")
    search_fields = ("full_name", "phone", "telegram_username")


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "client",
        "starts_at",
        "ends_at",
        "status",
        "hold_expires_at",
        "created_by",
        "guests",
        "deposit_amount",
        "amount_paid",
        "is_fully_paid",
        "revenue_mode",
        "source",
    )
    list_filter = ("status", "source", "revenue_mode", "is_fully_paid")
    search_fields = ("title", "client__full_name", "client__phone", "notes")
    filter_horizontal = ("categories",)
    inlines = [ExpenseLineInline, EventStaffPaymentInline, EventLogInline]


@admin.register(ExpenseLine)
class ExpenseLineAdmin(admin.ModelAdmin):
    list_display = ("id", "event", "kind", "amount", "staff_role", "created_at")
    list_filter = ("kind",)


@admin.register(EventStaffPayment)
class EventStaffPaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "event", "employee", "amount", "created_at")
    search_fields = ("employee__name", "event__title")


@admin.register(MonthlyHallRent)
class MonthlyHallRentAdmin(admin.ModelAdmin):
    list_display = ("year", "month", "amount", "utilities_amount", "comment", "updated_at")
    list_filter = ("year",)


@admin.register(HallSettings)
class HallSettingsAdmin(admin.ModelAdmin):
    list_display = (
        "default_hold_hours",
        "hold_expire_to",
        "max_events_per_day",
        "max_guests_per_day",
        "updated_at",
    )


@admin.register(EventLog)
class EventLogAdmin(admin.ModelAdmin):
    list_display = ("id", "event", "at", "actor", "message")
    list_filter = ("at",)


@admin.register(AvailabilityShare)
class AvailabilityShareAdmin(admin.ModelAdmin):
    list_display = (
        "token",
        "date_from",
        "date_to",
        "expires_at",
        "revoked_at",
        "created_by",
        "created_at",
    )
    list_filter = ("revoked_at",)


@admin.register(Scratchpad)
class ScratchpadAdmin(admin.ModelAdmin):
    list_display = ("slug", "updated_at")
    search_fields = ("slug",)

