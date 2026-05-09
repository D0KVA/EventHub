from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Notification, NotificationPreference


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'recipient', 'type', 'is_read', 'created_at')
    list_filter = ('type', 'is_read', 'created_at')
    search_fields = ('title', 'message', 'recipient__username', 'recipient__email')
    ordering = ('-created_at',)
    readonly_fields = ('created_at',)
    
    fieldsets = (
        (_('Основная информация'), {
            'fields': ('recipient', 'type', 'title', 'message', 'is_read')
        }),
        (_('Связанные объекты'), {
            'fields': ('event', 'application', 'certificate'),
            'classes': ('collapse',)
        }),
        (_('Системные поля'), {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(recipient=request.user)


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'email_application_accepted', 'browser_application_accepted')
    list_filter = ('email_application_accepted', 'browser_application_accepted')
    search_fields = ('user__username', 'user__email')
    ordering = ('user__username',)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(user=request.user)
