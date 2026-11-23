from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Wave 3: role on the authenticated user (owner | manager)."""

    class Role(models.TextChoices):
        OWNER = "owner", "Владелец"
        MANAGER = "manager", "Менеджер"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="Пользователь",
    )
    role = models.CharField(
        "Роль",
        max_length=16,
        choices=Role.choices,
        default=Role.OWNER,
        db_index=True,
    )
    full_name = models.CharField("ФИО", max_length=255, blank=True, default="")
    is_demo_readonly = models.BooleanField(
        "Демо только просмотр",
        default=False,
        help_text="Публичная витрина: чтение разрешено, запись запрещена.",
    )

    class Meta:
        verbose_name = "Профиль пользователя"
        verbose_name_plural = "Профили пользователей"

    def __str__(self) -> str:
        return f"{self.user.username} ({self.role})"
