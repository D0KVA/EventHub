from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import CertificateTemplate, Certificate


@admin.register(CertificateTemplate)
class CertificateTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'event', 'orientation', 'width', 'height', 'created_at')
    list_filter = ('orientation', 'created_at')
    search_fields = ('name', 'event__title')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        (_('Основная информация'), {
            'fields': ('event', 'name', 'background_image')
        }),
        (_('Настройки шаблона'), {
            'fields': ('orientation', 'width', 'height')
        }),
        (_('Фото участника'), {
            'fields': ('show_participant_photo', 'photo_x', 'photo_y', 'photo_width', 'photo_height')
        }),
        (_('Текстовые элементы'), {
            'fields': ('text_elements',)
        }),
        (_('Системные поля'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ('certificate_number', 'participant', 'event', 'generated_at')
    list_filter = ('generated_at', 'event')
    search_fields = ('certificate_number', 'participant__username', 'participant__email', 'event__title')
    ordering = ('-generated_at',)
    readonly_fields = ('certificate_number', 'generated_at', 'pdf_file')
    
    fieldsets = (
        (_('Сертификат'), {
            'fields': ('event', 'participant', 'template', 'certificate_number', 'pdf_file')
        }),
        (_('Системные поля'), {
            'fields': ('generated_at',),
            'classes': ('collapse',)
        }),
    )
