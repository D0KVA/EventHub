"""Summary: initial migration for notifications app."""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('certificates', '0003_initial'),
        ('events', '0002_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='NotificationPreference',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('email_application_accepted', models.BooleanField(default=True, verbose_name='Заявка принята')),
                ('email_application_rejected', models.BooleanField(default=True, verbose_name='Заявка отклонена')),
                ('email_event_reminder', models.BooleanField(default=True, verbose_name='Напоминание о мероприятии')),
                ('email_certificate_generated', models.BooleanField(default=True, verbose_name='Сертификат сгенерирован')),
                ('email_new_application', models.BooleanField(default=True, verbose_name='Новая заявка')),
                ('email_event_updated', models.BooleanField(default=False, verbose_name='Мероприятие обновлено')),
                ('email_event_cancelled', models.BooleanField(default=True, verbose_name='Мероприятие отменено')),
                ('browser_application_accepted', models.BooleanField(default=True, verbose_name='Заявка принята')),
                ('browser_application_rejected', models.BooleanField(default=True, verbose_name='Заявка отклонена')),
                ('browser_event_reminder', models.BooleanField(default=True, verbose_name='Напоминание о мероприятии')),
                ('browser_certificate_generated', models.BooleanField(default=True, verbose_name='Сертификат сгенерирован')),
                ('browser_new_application', models.BooleanField(default=True, verbose_name='Новая заявка')),
                ('browser_event_updated', models.BooleanField(default=False, verbose_name='Мероприятие обновлено')),
                ('browser_event_cancelled', models.BooleanField(default=True, verbose_name='Мероприятие отменено')),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='notification_preferences', to=settings.AUTH_USER_MODEL, verbose_name='Пользователь')),
            ],
            options={
                'verbose_name': 'Настройки уведомлений',
                'verbose_name_plural': 'Настройки уведомлений',
            },
        ),
        migrations.CreateModel(
            name='Notification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('type', models.CharField(choices=[('application_accepted', 'Заявка принята'), ('application_rejected', 'Заявка отклонена'), ('event_reminder', 'Напоминание о мероприятии'), ('certificate_generated', 'Сертификат сгенерирован'), ('new_application', 'Новая заявка'), ('event_updated', 'Мероприятие обновлено'), ('event_cancelled', 'Мероприятие отменено')], max_length=50, verbose_name='Тип уведомления')),
                ('title', models.CharField(max_length=200, verbose_name='Заголовок')),
                ('message', models.TextField(verbose_name='Сообщение')),
                ('is_read', models.BooleanField(default=False, verbose_name='Прочитано')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')),
                ('application', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='events.application', verbose_name='Заявка')),
                ('certificate', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='certificates.certificate', verbose_name='Сертификат')),
                ('event', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='events.event', verbose_name='Мероприятие')),
                ('recipient', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='notifications', to=settings.AUTH_USER_MODEL, verbose_name='Получатель')),
            ],
            options={
                'verbose_name': 'Уведомление',
                'verbose_name_plural': 'Уведомления',
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['recipient', 'is_read'], name='notificatio_recipie_4e3567_idx'), models.Index(fields=['type'], name='notificatio_type_ea918f_idx'), models.Index(fields=['created_at'], name='notificatio_created_46ad24_idx')],
            },
        ),
    ]
