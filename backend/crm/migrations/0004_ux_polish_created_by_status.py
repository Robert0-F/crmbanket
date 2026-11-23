# Generated manually for UX polish: created_by + status labels

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("crm", "0003_wave3_roles_hold_share"),
    ]

    operations = [
        migrations.AlterField(
            model_name="event",
            name="hold_expires_at",
            field=models.DateTimeField(
                blank=True,
                help_text="Дедлайн hold/брони (alias plan: hold_until).",
                null=True,
                verbose_name="Бронь до",
            ),
        ),
        migrations.AlterField(
            model_name="event",
            name="hold_released_reason",
            field=models.CharField(
                blank=True,
                default="",
                max_length=255,
                verbose_name="Причина снятия брони",
            ),
        ),
        migrations.AlterField(
            model_name="event",
            name="status",
            field=models.CharField(
                choices=[
                    ("draft", "Черновик"),
                    ("hold", "Бронь"),
                    ("booked", "Подтверждено"),
                    ("cancelled", "Отменено"),
                ],
                default="draft",
                max_length=16,
                verbose_name="Статус",
            ),
        ),
        migrations.AddField(
            model_name="event",
            name="created_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="created_events",
                to=settings.AUTH_USER_MODEL,
                verbose_name="Создал",
            ),
        ),
    ]
