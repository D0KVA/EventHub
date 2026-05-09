"""
Summary
-------
Модели API: ключи доступа (APIKey), аудит запросов (APILog) и токены устройств (DeviceToken).
Секретные значения генерируются криптостойко через `secrets`.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings


class APIKey(models.Model):
    """API ключи для доступа к API"""
    name = models.CharField(
        max_length=100,
        verbose_name=_('Название')
    )
    key = models.CharField(
        max_length=64,
        unique=True,
        verbose_name=_('API ключ')
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='api_keys',
        verbose_name=_('Пользователь')
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name=_('Активен')
    )
    permissions = models.JSONField(
        default=dict,
        verbose_name=_('Разрешения')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    last_used = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Последнее использование')
    )
    
    class Meta:
        verbose_name = _('API ключ')
        verbose_name_plural = _('API ключи')
        
    def __str__(self):
        return f"{self.name} - {self.user.username}"
    
    def save(self, *args, **kwargs):
        if not self.key:
            import secrets
            self.key = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)


class APILog(models.Model):
    """Лог запросов к API"""
    method = models.CharField(
        max_length=10,
        verbose_name=_('Метод')
    )
    endpoint = models.CharField(
        max_length=200,
        verbose_name=_('Эндпоинт')
    )
    status_code = models.IntegerField(
        verbose_name=_('Статус код')
    )
    response_time = models.FloatField(
        verbose_name=_('Время ответа (мс)')
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_('Пользователь')
    )
    api_key = models.ForeignKey(
        APIKey,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_('API ключ')
    )
    ip_address = models.GenericIPAddressField(
        verbose_name=_('IP адрес')
    )
    user_agent = models.TextField(
        blank=True,
        verbose_name=_('User Agent')
    )
    request_data = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('Данные запроса')
    )
    response_data = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('Данные ответа')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    
    class Meta:
        verbose_name = _('API лог')
        verbose_name_plural = _('API логи')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['api_key', 'created_at']),
            models.Index(fields=['endpoint', 'created_at']),
        ]
        
    def __str__(self):
        return f"{self.method} {self.endpoint} - {self.status_code}"


class DeviceToken(models.Model):
    """Токены устройств для push уведомлений"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='device_tokens',
        verbose_name=_('Пользователь')
    )
    token = models.CharField(
        max_length=255,
        unique=True,
        verbose_name=_('Токен устройства')
    )
    device_type = models.CharField(
        max_length=20,
        choices=[
            ('ios', 'iOS'),
            ('android', 'Android'),
            ('web', 'Web'),
        ],
        verbose_name=_('Тип устройства')
    )
    device_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_('Название устройства')
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name=_('Активен')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    last_used = models.DateTimeField(
        auto_now=True,
        verbose_name=_('Последнее использование')
    )
    
    class Meta:
        verbose_name = _('Токен устройства')
        verbose_name_plural = _('Токены устройств')
        unique_together = ['user', 'token']
        
    def __str__(self):
        return f"{self.user.username} - {self.device_type}"
