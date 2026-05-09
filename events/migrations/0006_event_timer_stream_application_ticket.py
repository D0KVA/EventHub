"""Summary: adds timer/stream/ticket fields to events and applications."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('events', '0005_building_remove_event_venue_event_format_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='event',
            name='is_time_limited',
            field=models.BooleanField(default=False, verbose_name='Событие с ограниченным временем (хакатон)'),
        ),
        migrations.AddField(
            model_name='event',
            name='registration_closes_minutes',
            field=models.PositiveIntegerField(blank=True, null=True, verbose_name='Закрыть регистрацию за N минут до начала'),
        ),
        migrations.AddField(
            model_name='event',
            name='stream_url',
            field=models.URLField(blank=True, help_text='YouTube, Vimeo, Twitch или другая платформа', verbose_name='Ссылка на трансляцию'),
        ),
        migrations.AddField(
            model_name='event',
            name='stream_platform',
            field=models.CharField(blank=True, max_length=50, verbose_name='Платформа трансляции'),
        ),
        migrations.AddField(
            model_name='event',
            name='stream_start',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Начало трансляции (если отличается от события)'),
        ),
        migrations.AddField(
            model_name='event',
            name='ticket_types',
            field=models.JSONField(blank=True, default=list, help_text='Список вариантов: например ["Участие", "Слушатель"]', verbose_name='Типы участия'),
        ),
        migrations.AddField(
            model_name='application',
            name='ticket_type',
            field=models.CharField(blank=True, help_text='Выбранный тип участия при подаче заявки', max_length=100, verbose_name='Тип участия'),
        ),
    ]
