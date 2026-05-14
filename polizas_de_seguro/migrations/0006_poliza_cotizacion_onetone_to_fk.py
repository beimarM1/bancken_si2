from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('cotizaciones', '0001_initial'),
        ('polizas_de_seguro', '0005_add_renovacion_poliza_cu18'),
    ]

    operations = [
        migrations.AlterField(
            model_name='poliza',
            name='cotizacion',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='polizas',
                to='cotizaciones.cotizacion',
            ),
        ),
    ]
