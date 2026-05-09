from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Category, Event, Application


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)
    ordering = ('name',)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'organizer', 'category', 'start_date', 'status', 'max_participants', 'current_participants', 'has_certificate')
    list_filter = ('status', 'category', 'has_certificate', 'is_public', 'start_date')
    search_fields = ('title', 'description', 'location')
    ordering = ('-start_date',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        (_('Основная информация'), {
            'fields': ('title', 'short_description', 'description', 'image', 'category')
        }),
        (_('Дата и место'), {
            'fields': ('start_date', 'end_date', 'location')
        }),
        (_('Участники'), {
            'fields': ('organizer', 'max_participants', 'current_participants')
        }),
        (_('Настройки'), {
            'fields': ('status', 'has_certificate', 'is_public')
        }),
        (_('Системные поля'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(organizer=request.user)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('participant', 'event', 'status', 'created_at')
    list_filter = ('status', 'created_at', 'event')
    search_fields = ('participant__username', 'participant__email', 'event__title')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        (_('Заявка'), {
            'fields': ('event', 'participant', 'status', 'comment')
        }),
        (_('Системные поля'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(event__organizer=request.user)
