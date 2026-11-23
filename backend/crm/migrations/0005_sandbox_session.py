from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("crm", "0004_ux_polish_created_by_status"),
    ]

    operations = [
        migrations.CreateModel(
            name="SandboxSession",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "token",
                    models.CharField(
                        db_index=True,
                        max_length=64,
                        unique=True,
                        verbose_name="Токен",
                    ),
                ),
                (
                    "db_path",
                    models.CharField(max_length=512, verbose_name="Путь к SQLite"),
                ),
                (
                    "auth_token",
                    models.CharField(
                        blank=True,
                        default="",
                        max_length=64,
                        verbose_name="Токен входа в песочницу",
                    ),
                ),
                ("expires_at", models.DateTimeField(verbose_name="Истекает")),
                (
                    "created_at",
                    models.DateTimeField(auto_now_add=True, verbose_name="Создан"),
                ),
                (
                    "wiped_at",
                    models.DateTimeField(
                        blank=True, null=True, verbose_name="Удалён"
                    ),
                ),
                (
                    "label",
                    models.CharField(
                        blank=True,
                        default="",
                        max_length=128,
                        verbose_name="Метка",
                    ),
                ),
            ],
            options={
                "verbose_name": "Песочница",
                "verbose_name_plural": "Песочницы",
                "ordering": ["-created_at"],
            },
        ),
    ]
