from rest_framework.permissions import SAFE_METHODS, BasePermission

from accounts.roles import (
    get_user_role,
    is_demo_readonly,
    is_manager,
    is_owner,
    is_owner_or_manager,
)
from accounts.models import UserProfile


class IsActiveAuthenticated(BasePermission):
    """Reject inactive users even if they still hold a Token."""

    message = "Недостаточно прав."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active)


class DemoReadonlyGuard(BasePermission):
    """
    Demo showcase users may only use safe HTTP methods.
    Mutating requests get 403 with code demo_readonly (see exception handler).
    """

    message = "Демо-витрина только для просмотра."
    code = "demo_readonly"

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        if is_demo_readonly(request.user):
            return False
        return True


class IsOwner(BasePermission):
    message = "Недостаточно прав."

    def has_permission(self, request, view):
        return is_owner(request.user)


class IsOwnerOrManager(BasePermission):
    message = "Недостаточно прав."

    def has_permission(self, request, view):
        return is_owner_or_manager(request.user)


class IsOwnerOrReadOnlyManager(BasePermission):
    """
    Managers may GET/HEAD/OPTIONS; write methods require owner.
    Used for Employees create/update/deactivate.
    """

    message = "Недостаточно прав."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated or not request.user.is_active:
            return False
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return is_owner_or_manager(request.user)
        return is_owner(request.user)


class DenyManagerExpensePnL(BasePermission):
    """Managers cannot touch expense lines / hall rent / stats (owner-only money)."""

    message = "Недостаточно прав."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated or not request.user.is_active:
            return False
        if is_owner(request.user):
            return True
        if is_manager(request.user):
            return False
        return False


def require_owner_role(user) -> bool:
    return get_user_role(user) == UserProfile.Role.OWNER and user.is_active
