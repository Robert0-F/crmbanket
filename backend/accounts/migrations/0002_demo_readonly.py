from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_wave3_roles_hold_share"),
    ]

    operations = [
        migrations.AddField(
            model_name="userprofile",
            name="is_demo_readonly",
            field=models.BooleanField(
                default=False,
                help_text="Публичная витрина: чтение разрешено, запись запрещена.",
                verbose_name="Демо только просмотр",
            ),
        ),
    ]
