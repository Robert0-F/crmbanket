from django.urls import include, path
from rest_framework.routers import DefaultRouter

from crm.api.views import (
    CalendarView,
    CategoryViewSet,
    ClientViewSet,
    EmployeeViewSet,
    EventStaffPaymentViewSet,
    EventViewSet,
    ExpenseLineViewSet,
    MonthlyHallRentViewSet,
    StaffRoleViewSet,
    StatsSummaryView,
    health,
)

router = DefaultRouter()
router.register("clients", ClientViewSet, basename="client")
router.register("employees", EmployeeViewSet, basename="employee")
router.register("events", EventViewSet, basename="event")
router.register("expenses", ExpenseLineViewSet, basename="expense")
router.register("staff-payments", EventStaffPaymentViewSet, basename="staff-payment")
router.register("hall-rents", MonthlyHallRentViewSet, basename="hall-rent")
router.register("staff-roles", StaffRoleViewSet, basename="staff-role")
router.register("categories", CategoryViewSet, basename="category")

urlpatterns = [
    path("health/", health, name="health"),
    path("calendar/", CalendarView.as_view(), name="calendar"),
    path("stats/summary/", StatsSummaryView.as_view(), name="stats-summary"),
    path("", include(router.urls)),
]
