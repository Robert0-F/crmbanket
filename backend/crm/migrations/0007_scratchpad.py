from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("crm", "0006_monthly_hall_rent_utilities"),
    ]

    operations = [
        migrations.CreateModel(
            name="Scratchpad",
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
                    "slug",
                    models.SlugField(max_length=64, unique=True, verbose_name="Слаг"),
                ),
                (
                    "content",
                    models.TextField(blank=True, default="", verbose_name="Текст"),
                ),
                (
                    "updated_at",
                    models.DateTimeField(auto_now=True, verbose_name="Обновлён"),
                ),
            ],
            options={
                "verbose_name": "Блокнот",
                "verbose_name_plural": "Блокноты",
                "ordering": ["-updated_at"],
            },
        ),
    ]
