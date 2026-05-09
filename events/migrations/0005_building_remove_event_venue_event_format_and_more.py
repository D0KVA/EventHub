"""Summary: introduces buildings, event format and related fields."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('events', '0004_room_venue_alter_event_location_event_room_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='Building',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, verbose_name='Название здания')),
                ('description', models.TextField(blank=True, verbose_name='Описание')),
                ('address', models.CharField(max_length=500, verbose_name='Адрес')),
                ('image', models.ImageField(upload_to='buildings/', verbose_name='Изображение здания')),
                ('is_active', models.BooleanField(default=True, verbose_name='Активно')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')),
            ],
            options={
                'verbose_name': 'Здание',
                'verbose_name_plural': 'Здания',
                'ordering': ['name'],
            },
        ),
        migrations.RemoveField(
            model_name='event',
            name='venue',
        ),
        migrations.AddField(
            model_name='event',
            name='format',
            field=models.CharField(choices=[('offline', 'Очно'), ('online', 'Онлайн'), ('hybrid', 'Гибридный формат')], default='offline', max_length=20, verbose_name='Формат мероприятия'),
        ),
        migrations.AddField(
            model_name='event',
            name='online_link',
            field=models.URLField(blank=True, help_text='Ссылка на Zoom, Teams, YouTube и т.д.', verbose_name='Ссылка на онлайн мероприятие'),
        ),
        migrations.AddField(
            model_name='event',
            name='online_platform',
            field=models.CharField(blank=True, help_text='Например: Zoom, Microsoft Teams, YouTube', max_length=100, verbose_name='Онлайн платформа'),
        ),
        migrations.AlterField(
            model_name='event',
            name='location',
            field=models.CharField(blank=True, max_length=500, verbose_name='Место проведения/дополнительная информация'),
        ),
        migrations.CreateModel(
            name='ApplicationRequirement',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, verbose_name='Название требования')),
                ('requirement_type', models.CharField(choices=[('text', 'Текстовое поле'), ('textarea', 'Область текста'), ('email', 'Email'), ('phone', 'Телефон'), ('number', 'Число'), ('date', 'Дата'), ('file', 'Файл'), ('checkbox', 'Галочка'), ('radio', 'Выбор одного варианта'), ('select', 'Выпадающий список')], max_length=20, verbose_name='Тип требования')),
                ('description', models.TextField(blank=True, verbose_name='Описание')),
                ('is_required', models.BooleanField(default=True, verbose_name='Обязательное поле')),
                ('default_value', models.TextField(blank=True, verbose_name='Значение по умолчанию')),
                ('validation_rules', models.JSONField(blank=True, default=dict, help_text='JSON с правилами валидации (min_length, max_length, pattern и т.д.)', verbose_name='Правила валидации')),
                ('options', models.JSONField(blank=True, default=list, help_text='Список вариантов для radio и select полей', verbose_name='Варианты выбора')),
                ('order', models.PositiveIntegerField(default=0, verbose_name='Порядок отображения')),
                ('is_active', models.BooleanField(default=True, verbose_name='Активно')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')),
                ('event', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='application_requirements', to='events.event', verbose_name='Мероприятие')),
            ],
            options={
                'verbose_name': 'Требование к заявке',
                'verbose_name_plural': 'Требования к заявкам',
                'ordering': ['order', 'id'],
            },
        ),
        migrations.AddField(
            model_name='event',
            name='building',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='events.building', verbose_name='Здание'),
        ),
        migrations.CreateModel(
            name='ApplicationData',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('value', models.TextField(verbose_name='Значение')),
                ('file_data', models.FileField(blank=True, null=True, upload_to='application_files/', verbose_name='Файл')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')),
                ('application', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='custom_data', to='events.application', verbose_name='Заявка')),
                ('requirement', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='events.applicationrequirement', verbose_name='Требование')),
            ],
            options={
                'verbose_name': 'Данные заявки',
                'verbose_name_plural': 'Данные заявок',
                'unique_together': {('application', 'requirement')},
            },
        ),
    ]
