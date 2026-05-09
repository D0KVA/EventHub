from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Calendar, CalendarEvent, EventSchedule, EventAttendance, CalendarShare


@admin.register(Calendar)
class CalendarAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'color', 'is_default', 'is_public', 'created_at')
    list_filter = ('is_default', 'is_public', 'created_at')
    search_fields = ('name', 'owner__username', 'owner__email')
    ordering = ('-created_at',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(owner=request.user)


@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ('event', 'calendar', 'start_time', 'end_time', 'is_recurring')
    list_filter = ('is_recurring', 'calendar', 'created_at')
    search_fields = ('event__title', 'calendar__name')
    ordering = ('-start_time',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(calendar__owner=request.user)


@admin.register(EventSchedule)
class EventScheduleAdmin(admin.ModelAdmin):
    list_display = ('title', 'event', 'start_time', 'end_time', 'location', 'speaker', 'is_required')
    list_filter = ('is_required', 'event', 'created_at')
    search_fields = ('title', 'event__title', 'location', 'speaker')
    ordering = ('start_time',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(event__organizer=request.user)


@admin.register(EventAttendance)
class EventAttendanceAdmin(admin.ModelAdmin):
    list_display = ('schedule', 'participant', 'attended', 'check_in_time', 'check_out_time')
    list_filter = ('attended', 'created_at')
    search_fields = ('schedule__title', 'participant__username', 'participant__email')
    ordering = ('-created_at',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(schedule__event__organizer=request.user)


@admin.register(CalendarShare)
class CalendarShareAdmin(admin.ModelAdmin):
    list_display = ('calendar', 'shared_with', 'permission', 'created_at')
    list_filter = ('permission', 'created_at')
    search_fields = ('calendar__name', 'shared_with__username', 'shared_with__email')
    ordering = ('-created_at',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(calendar__owner=request.user)
