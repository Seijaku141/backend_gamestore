from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tienda", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="pedido",
            name="metodo_pago",
            field=models.CharField(
                blank=True,
                choices=[("tarjeta", "Tarjeta"), ("transferencia", "Transferencia"), ("efectivo", "Efectivo en tienda")],
                max_length=15,
            ),
        ),
        migrations.AddField(
            model_name="pedido",
            name="pagado_en",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
