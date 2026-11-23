"""Helpers for Wave 3 owner/manager roles."""

from __future__ import annotations

from django.contrib.auth import get_user_model

from accounts.models import UserProfile

User = get_user_model()


def ensure_profile(user) -> UserProfile:
    """Return profile, creating a sensible default for legacy users."""
    try:
        return user.profile
    except UserProfile.DoesNotExist:
        role = (
            UserProfile.Role.OWNER
            if (user.is_superuser or user.is_staff)
            else UserProfile.Role.MANAGER
        )
        full_name = (
            f"{user.first_name} {user.last_name}".strip()
            or user.get_full_name()
            or user.username
        )
        return UserProfile.objects.create(
            user=user, role=role, full_name=full_name
        )


def get_user_role(user) -> str:
    if user is None or not getattr(user, "is_authenticated", False):
        return ""
    return ensure_profile(user).role


def is_owner(user) -> bool:
    return bool(user and user.is_authenticated and user.is_active and get_user_role(user) == UserProfile.Role.OWNER)


def is_manager(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and user.is_active
        and get_user_role(user) == UserProfile.Role.MANAGER
    )


def is_owner_or_manager(user) -> bool:
    return is_owner(user) or is_manager(user)


def is_demo_readonly(user) -> bool:
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    return bool(ensure_profile(user).is_demo_readonly)


def user_public_dict(user) -> dict:
    profile = ensure_profile(user)
    return {
        "id": user.id,
        "username": user.username,
        "full_name": profile.full_name or user.get_full_name() or user.username,
        "role": profile.role,
        "is_active": user.is_active,
        "is_demo_readonly": bool(profile.is_demo_readonly),
    }
