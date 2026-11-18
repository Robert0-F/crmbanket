from django.contrib import admin

from .models import (
    Category,
    Client,
    Employee,
    Event,
    EventStaffPayment,
    ExpenseLine,
    MonthlyHallRent,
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
    inlines = [ExpenseLineInline, EventStaffPaymentInline]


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
    list_display = ("year", "month", "amount", "comment", "updated_at")
    list_filter = ("year",)
