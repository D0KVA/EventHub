"""
Summary
-------
Кастомная модель пользователя (AUTH_USER_MODEL) с ролями и настройками профиля
(телефон, аватар, дата рождения, тема оформления).
"""

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    ROLE_CHOICES = [
        ('admin', _('Администратор')),
        ('organizer', _('Организатор')),
        ('participant', _('Участник')),
    ]
    
    role = models.CharField(
        max_length=20, 
        choices=ROLE_CHOICES, 
        default='participant',
        verbose_name=_('Роль')
    )
    phone = models.CharField(
        max_length=20, 
        blank=True, 
        null=True,
        verbose_name=_('Телефон')
    )
    avatar = models.ImageField(
        upload_to='avatars/', 
        blank=True, 
        null=True,
        verbose_name=_('Аватар')
    )
    date_of_birth = models.DateField(
        blank=True, 
        null=True,
        verbose_name=_('Дата рождения')
    )
    THEME_CHOICES = [
        ('light', _('Светлая')),
        ('dark', _('Тёмная')),
    ]
    theme = models.CharField(
        max_length=10,
        choices=THEME_CHOICES,
        default='light',
        verbose_name=_('Тема оформления')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('Дата обновления')
    )
    
    class Meta:
        verbose_name = _('Пользователь')
        verbose_name_plural = _('Пользователи')
        
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    @property
    def is_admin(self):
        return self.role == 'admin'
    
    @property
    def is_organizer(self):
        return self.role == 'organizer'
    
    @property
    def is_participant(self):
        return self.role == 'participant'
