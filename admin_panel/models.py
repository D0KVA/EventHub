from django.db import models
from django.conf import settings


class AdminLog(models.Model):
    """Лог действий администратора для страницы «Логи»."""
    ACTION_CHOICES = [
        ('create', 'Создание'),
        ('update', 'Изменение'),
        ('delete', 'Удаление'),
        ('backup', 'Резервная копия'),
        ('login', 'Вход'),
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Пользователь',
    )
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, verbose_name='Действие')
    model_name = models.CharField(max_length=100, blank=True, verbose_name='Модель')
    object_repr = models.CharField(max_length=255, blank=True, verbose_name='Объект')
    message = models.TextField(blank=True, verbose_name='Сообщение')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Запись лога'
        verbose_name_plural = 'Логи администратора'

    def __str__(self):
        return f"{self.get_action_display()} — {self.created_at.strftime('%d.%m.%Y %H:%M')}"
