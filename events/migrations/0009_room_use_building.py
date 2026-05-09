"""Summary: updates Room to reference Building."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('events', '0008_building_image_optional'),
    ]

    operations = [
        migrations.AddField(
            model_name='room',
            name='building',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='rooms',
                to='events.building',
                verbose_name='Здание',
            ),
        ),
        migrations.AddField(
            model_name='room',
            name='has_computers',
            field=models.BooleanField(default=False, verbose_name='Есть компьютеры'),
        ),
        migrations.AddField(
            model_name='room',
            name='has_projector',
            field=models.BooleanField(default=True, verbose_name='Есть проектор'),
        ),
        migrations.AddField(
            model_name='room',
            name='has_wifi',
            field=models.BooleanField(default=True, verbose_name='Есть Wi-Fi'),
        ),
        migrations.RemoveField(
            model_name='room',
            name='venue',
        ),
        migrations.AlterModelOptions(
            name='room',
            options={'ordering': ['building', 'name'], 'verbose_name': 'Аудитория/зал', 'verbose_name_plural': 'Аудитории/залы'},
        ),
    ]
