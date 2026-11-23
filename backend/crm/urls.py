from django.urls import include, path
from rest_framework.routers import DefaultRouter

from crm.api.views import (
    AvailabilityShareViewSet,
    CalendarView,
    CategoryViewSet,
    ClientViewSet,
    EmployeeViewSet,
    EventStaffPaymentViewSet,
    EventViewSet,
    ExpenseLineViewSet,
    HallSettingsView,
    ManagerUserViewSet,
    MonthlyHallRentViewSet,
    PublicAvailabilityView,
    StaffDaysEmployeeView,
    StaffDaysOverviewView,
    StaffDaysReportView,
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
router.register("users/managers", ManagerUserViewSet, basename="manager-user")
router.register(
    "availability-shares", AvailabilityShareViewSet, basename="availability-share"
)

urlpatterns = [
    path("health/", health, name="health"),
    path("calendar/", CalendarView.as_view(), name="calendar"),
    path("stats/summary/", StatsSummaryView.as_view(), name="stats-summary"),
    path("reports/staff-days/", StaffDaysReportView.as_view(), name="staff-days-report"),
    path(
        "reports/staff-days/overview/",
        StaffDaysOverviewView.as_view(),
        name="staff-days-overview",
    ),
    path(
        "reports/staff-days/employee/<int:employee_id>/",
        StaffDaysEmployeeView.as_view(),
        name="staff-days-employee",
    ),
    path("hall-settings/", HallSettingsView.as_view(), name="hall-settings"),
    path(
        "public/availability/<str:token>/",
        PublicAvailabilityView.as_view(),
        name="public-availability",
    ),
    path("", include(router.urls)),
]
