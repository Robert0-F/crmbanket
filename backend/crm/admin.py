from django.contrib import admin

from .models import Category, Client, Event, ExpenseLine, StaffRole


@admin.register(StaffRole)
class StaffRoleAdmin(admin.ModelAdmin):
    list_display = ("code", "name_ru", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("code", "name_ru", "kind")
    list_filter = ("kind",)


class ExpenseLineInline(admin.TabularInline):
    model = ExpenseLine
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
        "revenue_mode",
        "source",
    )
    list_filter = ("status", "source", "revenue_mode")
    search_fields = ("title", "client__full_name", "client__phone", "notes")
    filter_horizontal = ("categories",)
    inlines = [ExpenseLineInline]


@admin.register(ExpenseLine)
class ExpenseLineAdmin(admin.ModelAdmin):
    list_display = ("id", "event", "kind", "amount", "staff_role", "created_at")
    list_filter = ("kind",)
