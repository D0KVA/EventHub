"""Summary: initial migration for event_calendar app."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('events', '0003_rating_review'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Calendar',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, verbose_name='Название календаря')),
                ('color', models.CharField(default='#4a9eff', max_length=7, verbose_name='Цвет')),
                ('is_default', models.BooleanField(default=False, verbose_name='Календарь по умолчанию')),
                ('is_public', models.BooleanField(default=False, verbose_name='Публичный календарь')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')),
                ('owner', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='calendars', to=settings.AUTH_USER_MODEL, verbose_name='Владелец')),
            ],
            options={
                'db_table': 'calendar_calendar',
                'verbose_name': 'Календарь',
                'verbose_name_plural': 'Календари',
                'unique_together': {('owner', 'name')},
            },
        ),
        migrations.CreateModel(
            name='EventSchedule',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=200, verbose_name='Название')),
                ('description', models.TextField(blank=True, verbose_name='Описание')),
                ('start_time', models.DateTimeField(verbose_name='Время начала')),
                ('end_time', models.DateTimeField(verbose_name='Время окончания')),
                ('location', models.CharField(blank=True, max_length=200, verbose_name='Место')),
                ('speaker', models.CharField(blank=True, max_length=100, verbose_name='Спикер')),
                ('max_participants', models.IntegerField(blank=True, null=True, verbose_name='Максимум участников')),
                ('current_participants', models.IntegerField(default=0, verbose_name='Текущие участники')),
                ('is_required', models.BooleanField(default=False, verbose_name='Обязательное участие')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')),
                ('event', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='schedules', to='events.event', verbose_name='Мероприятие')),
            ],
            options={
                'db_table': 'calendar_eventschedule',
                'verbose_name': 'Расписание',
                'verbose_name_plural': 'Расписания',
                'ordering': ['start_time'],
            },
        ),
        migrations.CreateModel(
            name='CalendarEvent',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('start_time', models.DateTimeField(verbose_name='Время начала')),
                ('end_time', models.DateTimeField(verbose_name='Время окончания')),
                ('is_recurring', models.BooleanField(default=False, verbose_name='Повторяющееся')),
                ('recurrence_rule', models.JSONField(blank=True, default=dict, verbose_name='Правило повторения')),
                ('reminder_time', models.IntegerField(default=60, verbose_name='Время напоминания (минуты)')),
                ('notes', models.TextField(blank=True, verbose_name='Заметки')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')),
                ('calendar', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='calendar_events', to='event_calendar.calendar', verbose_name='Календарь')),
                ('event', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='calendar_events', to='events.event', verbose_name='Мероприятие')),
            ],
            options={
                'db_table': 'calendar_calendarevent',
                'verbose_name': 'Событие календаря',
                'verbose_name_plural': 'События календаря',
                'unique_together': {('calendar', 'event')},
            },
        ),
        migrations.CreateModel(
            name='CalendarShare',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('permission', models.CharField(choices=[('read', 'Только чтение'), ('write', 'Чтение и запись'), ('admin', 'Полные права')], default='read', max_length=20, verbose_name='Права доступа')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')),
                ('calendar', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='shares', to='event_calendar.calendar', verbose_name='Календарь')),
                ('shared_with', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='shared_calendars', to=settings.AUTH_USER_MODEL, verbose_name='Поделиться с')),
            ],
            options={
                'db_table': 'calendar_calendarshare',
                'verbose_name': 'Доступ к календарю',
                'verbose_name_plural': 'Доступы к календарю',
                'unique_together': {('calendar', 'shared_with')},
            },
        ),
        migrations.CreateModel(
            name='EventAttendance',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('attended', models.BooleanField(default=False, verbose_name='Присутствовал')),
                ('check_in_time', models.DateTimeField(blank=True, null=True, verbose_name='Время регистрации')),
                ('check_out_time', models.DateTimeField(blank=True, null=True, verbose_name='Время выхода')),
                ('notes', models.TextField(blank=True, verbose_name='Заметки')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')),
                ('participant', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attendances', to=settings.AUTH_USER_MODEL, verbose_name='Участник')),
                ('schedule', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attendances', to='event_calendar.eventschedule', verbose_name='Расписание')),
            ],
            options={
                'db_table': 'calendar_eventattendance',
                'verbose_name': 'Посещаемость',
                'verbose_name_plural': 'Посещаемость',
                'unique_together': {('schedule', 'participant')},
            },
        ),
    ]
