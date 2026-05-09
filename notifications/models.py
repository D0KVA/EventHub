"""
Summary
-------
Модели уведомлений: хранение уведомлений пользователя и его предпочтений доставки.
Используется API и UI для отображения ленты уведомлений и действий по ним.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings


class Notification(models.Model):
    TYPE_CHOICES = [
        ('application_accepted', _('Заявка принята')),
        ('application_rejected', _('Заявка отклонена')),
        ('event_reminder', _('Напоминание о мероприятии')),
        ('certificate_generated', _('Сертификат сгенерирован')),
        ('new_application', _('Новая заявка')),
        ('event_updated', _('Мероприятие обновлено')),
        ('event_cancelled', _('Мероприятие отменено')),
    ]
    
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name=_('Получатель')
    )
    type = models.CharField(
        max_length=50,
        choices=TYPE_CHOICES,
        verbose_name=_('Тип уведомления')
    )
    title = models.CharField(
        max_length=200,
        verbose_name=_('Заголовок')
    )
    message = models.TextField(
        verbose_name=_('Сообщение')
    )
    is_read = models.BooleanField(
        default=False,
        verbose_name=_('Прочитано')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    
    event = models.ForeignKey(
        'events.Event',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_('Мероприятие')
    )
    application = models.ForeignKey(
        'events.Application',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_('Заявка')
    )
    certificate = models.ForeignKey(
        'certificates.Certificate',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_('Сертификат')
    )
    
    class Meta:
        verbose_name = _('Уведомление')
        verbose_name_plural = _('Уведомления')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['type']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.recipient.username}"
    
    @classmethod
    def create_notification(cls, recipient, type, title, message, **kwargs):
        """Создание уведомления"""
        return cls.objects.create(
            recipient=recipient,
            type=type,
            title=title,
            message=message,
            **kwargs
        )
    
    def mark_as_read(self):
        """Пометить как прочитанное"""
        self.is_read = True
        self.save(update_fields=['is_read'])
    
    @property
    def icon_class(self):
        """Возвращает иконку для типа уведомления"""
        icons = {
            'application_accepted': 'bi-check-circle text-success',
            'application_rejected': 'bi-x-circle text-danger',
            'event_reminder': 'bi-calendar-event text-primary',
            'certificate_generated': 'bi-award text-warning',
            'new_application': 'bi-person-plus text-info',
            'event_updated': 'bi-pencil-square text-secondary',
            'event_cancelled': 'bi-x-circle text-danger',
        }
        return icons.get(self.type, 'bi-info-circle')
    
    @property
    def action_url(self):
        """Возвращает URL для действия"""
        if self.type == 'application_accepted' and self.application:
            return f"/events/{self.application.event.pk}/"
        elif self.type == 'application_rejected' and self.application:
            return f"/events/{self.application.event.pk}/"
        elif self.type == 'event_reminder' and self.event:
            return f"/events/{self.event.pk}/"
        elif self.type == 'certificate_generated' and self.certificate:
            return f"/certificates/download/{self.certificate.pk}/"
        elif self.type == 'new_application' and self.application:
            return f"/events/{self.application.event.pk}/applications/"
        elif self.type == 'event_updated' and self.event:
            return f"/events/{self.event.pk}/"
        elif self.type == 'event_cancelled' and self.event:
            return f"/events/{self.event.pk}/"
        return "#"


class NotificationPreference(models.Model):
    """Настройки уведомлений пользователя"""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notification_preferences',
        verbose_name=_('Пользователь')
    )
    
    email_application_accepted = models.BooleanField(default=True, verbose_name=_('Заявка принята'))
    email_application_rejected = models.BooleanField(default=True, verbose_name=_('Заявка отклонена'))
    email_event_reminder = models.BooleanField(default=True, verbose_name=_('Напоминание о мероприятии'))
    email_certificate_generated = models.BooleanField(default=True, verbose_name=_('Сертификат сгенерирован'))
    email_new_application = models.BooleanField(default=True, verbose_name=_('Новая заявка'))
    email_event_updated = models.BooleanField(default=False, verbose_name=_('Мероприятие обновлено'))
    email_event_cancelled = models.BooleanField(default=True, verbose_name=_('Мероприятие отменено'))
    
    browser_application_accepted = models.BooleanField(default=True, verbose_name=_('Заявка принята'))
    browser_application_rejected = models.BooleanField(default=True, verbose_name=_('Заявка отклонена'))
    browser_event_reminder = models.BooleanField(default=True, verbose_name=_('Напоминание о мероприятии'))
    browser_certificate_generated = models.BooleanField(default=True, verbose_name=_('Сертификат сгенерирован'))
    browser_new_application = models.BooleanField(default=True, verbose_name=_('Новая заявка'))
    browser_event_updated = models.BooleanField(default=False, verbose_name=_('Мероприятие обновлено'))
    browser_event_cancelled = models.BooleanField(default=True, verbose_name=_('Мероприятие отменено'))
    
    class Meta:
        verbose_name = _('Настройки уведомлений')
        verbose_name_plural = _('Настройки уведомлений')
    
    def __str__(self):
        return f"Настройки уведомлений - {self.user.username}"
    
    def should_send_email(self, notification_type):
        """Проверить, нужно ли отправлять email уведомление"""
        field_name = f'email_{notification_type}'
        return getattr(self, field_name, False)
    
    def should_show_browser(self, notification_type):
        """Проверить, нужно ли показывать браузерное уведомление"""
        field_name = f'browser_{notification_type}'
        return getattr(self, field_name, False)
