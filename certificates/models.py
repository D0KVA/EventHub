"""
Summary
-------
Модели сертификатов: шаблон сертификата для мероприятия и выданные сертификаты участникам.
Шаблон хранит параметры страницы и JSON описания элементов.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings


class CertificateTemplate(models.Model):
    ORIENTATION_CHOICES = [
        ('portrait', _('Портрет')),
        ('landscape', _('Альбом')),
    ]
    
    event = models.OneToOneField(
        'events.Event', 
        on_delete=models.CASCADE, 
        verbose_name=_('Мероприятие')
    )
    name = models.CharField(max_length=200, verbose_name=_('Название шаблона'))
    background_image = models.ImageField(
        upload_to='certificate_templates/', 
        verbose_name=_('Фоновое изображение')
    )
    orientation = models.CharField(
        max_length=20, 
        choices=ORIENTATION_CHOICES, 
        default='landscape',
        verbose_name=_('Ориентация')
    )
    width = models.PositiveIntegerField(default=800, verbose_name=_('Ширина (px)'))
    height = models.PositiveIntegerField(default=600, verbose_name=_('Высота (px)'))
    
    text_elements = models.JSONField(
        default=dict,
        verbose_name=_('Текстовые элементы'),
        help_text=_('JSON с описанием текстовых элементов')
    )
    
    show_participant_photo = models.BooleanField(
        default=False,
        verbose_name=_('Показать фото участника')
    )
    photo_x = models.PositiveIntegerField(
        default=0,
        verbose_name=_('X координата фото')
    )
    photo_y = models.PositiveIntegerField(
        default=0,
        verbose_name=_('Y координата фото')
    )
    photo_width = models.PositiveIntegerField(
        default=100,
        verbose_name=_('Ширина фото')
    )
    photo_height = models.PositiveIntegerField(
        default=100,
        verbose_name=_('Высота фото')
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Дата создания'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('Дата обновления'))
    
    class Meta:
        verbose_name = _('Шаблон сертификата')
        verbose_name_plural = _('Шаблоны сертификатов')
        
    def __str__(self):
        return f"{self.name} - {self.event.title}"
    
    def get_text_elements(self):
        """Возвращает текстовые элементы как словарь"""
        return self.text_elements or {}
    
    def set_text_elements(self, elements):
        """Устанавливает текстовые элементы"""
        self.text_elements = elements


class Certificate(models.Model):
    event = models.ForeignKey(
        'events.Event', 
        on_delete=models.CASCADE, 
        verbose_name=_('Мероприятие')
    )
    participant = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        verbose_name=_('Участник')
    )
    template = models.ForeignKey(
        CertificateTemplate, 
        on_delete=models.CASCADE, 
        verbose_name=_('Шаблон')
    )
    certificate_number = models.CharField(
        max_length=50, 
        unique=True,
        verbose_name=_('Номер сертификата')
    )
    generated_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата генерации')
    )
    pdf_file = models.FileField(
        upload_to='certificates/',
        verbose_name=_('PDF файл')
    )
    
    class Meta:
        verbose_name = _('Сертификат')
        verbose_name_plural = _('Сертификаты')
        unique_together = ['event', 'participant']
        
    def __str__(self):
        return f"Сертификат {self.certificate_number} - {self.participant.username}"
