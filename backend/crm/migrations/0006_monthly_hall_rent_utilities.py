from decimal import Decimal

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("crm", "0005_sandbox_session"),
    ]

    operations = [
        migrations.AlterField(
            model_name="monthlyhallrent",
            name="amount",
            field=models.DecimalField(
                decimal_places=2, max_digits=12, verbose_name="Аренда зала"
            ),
        ),
        migrations.AddField(
            model_name="monthlyhallrent",
            name="utilities_amount",
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal("0"),
                max_digits=12,
                verbose_name="Коммунальные услуги",
            ),
        ),
    ]
