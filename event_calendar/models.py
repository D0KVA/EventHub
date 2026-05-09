from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.utils import timezone
from events.models import Event


class Calendar(models.Model):
    """Календарь пользователя"""
    name = models.CharField(
        max_length=100,
        verbose_name=_('Название календаря')
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='calendars',
        verbose_name=_('Владелец')
    )
    color = models.CharField(
        max_length=7,
        default='#4a9eff',
        verbose_name=_('Цвет')
    )
    is_default = models.BooleanField(
        default=False,
        verbose_name=_('Календарь по умолчанию')
    )
    is_public = models.BooleanField(
        default=False,
        verbose_name=_('Публичный календарь')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    
    class Meta:
        db_table = 'calendar_calendar'
        verbose_name = _('Календарь')
        verbose_name_plural = _('Календари')
        unique_together = ['owner', 'name']
        
    def __str__(self):
        return f"{self.name} - {self.owner.username}"
    
    def save(self, *args, **kwargs):
        if self.is_default:
            Calendar.objects.filter(owner=self.owner, is_default=True).update(is_default=False)
        super().save(*args, **kwargs)


class CalendarEvent(models.Model):
    """Событие в календаре"""
    calendar = models.ForeignKey(
        Calendar,
        on_delete=models.CASCADE,
        related_name='calendar_events',
        verbose_name=_('Календарь')
    )
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='calendar_events',
        verbose_name=_('Мероприятие')
    )
    start_time = models.DateTimeField(
        verbose_name=_('Время начала')
    )
    end_time = models.DateTimeField(
        verbose_name=_('Время окончания')
    )
    is_recurring = models.BooleanField(
        default=False,
        verbose_name=_('Повторяющееся')
    )
    recurrence_rule = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('Правило повторения')
    )
    reminder_time = models.IntegerField(
        default=60,
        verbose_name=_('Время напоминания (минуты)')
    )
    notes = models.TextField(
        blank=True,
        verbose_name=_('Заметки')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    
    class Meta:
        db_table = 'calendar_calendarevent'
        verbose_name = _('Событие календаря')
        verbose_name_plural = _('События календаря')
        unique_together = ['calendar', 'event']
        
    def __str__(self):
        return f"{self.event.title} - {self.calendar.name}"


class EventSchedule(models.Model):
    """Расписание мероприятия"""
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='schedules',
        verbose_name=_('Мероприятие')
    )
    title = models.CharField(
        max_length=200,
        verbose_name=_('Название')
    )
    description = models.TextField(
        blank=True,
        verbose_name=_('Описание')
    )
    start_time = models.DateTimeField(
        verbose_name=_('Время начала')
    )
    end_time = models.DateTimeField(
        verbose_name=_('Время окончания')
    )
    location = models.CharField(
        max_length=200,
        blank=True,
        verbose_name=_('Место')
    )
    speaker = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_('Спикер')
    )
    max_participants = models.IntegerField(
        null=True,
        blank=True,
        verbose_name=_('Максимум участников')
    )
    current_participants = models.IntegerField(
        default=0,
        verbose_name=_('Текущие участники')
    )
    is_required = models.BooleanField(
        default=False,
        verbose_name=_('Обязательное участие')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    
    class Meta:
        db_table = 'calendar_eventschedule'
        verbose_name = _('Расписание')
        verbose_name_plural = _('Расписания')
        ordering = ['start_time']
        
    def __str__(self):
        return f"{self.title} - {self.event.title}"
    
    @property
    def is_full(self):
        if self.max_participants:
            return self.current_participants >= self.max_participants
        return False
    
    @property
    def can_register(self):
        return (not self.is_full and 
                self.start_time > timezone.now())


class EventAttendance(models.Model):
    """Посещаемость мероприятий"""
    schedule = models.ForeignKey(
        EventSchedule,
        on_delete=models.CASCADE,
        related_name='attendances',
        verbose_name=_('Расписание')
    )
    participant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='attendances',
        verbose_name=_('Участник')
    )
    attended = models.BooleanField(
        default=False,
        verbose_name=_('Присутствовал')
    )
    check_in_time = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Время регистрации')
    )
    check_out_time = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Время выхода')
    )
    notes = models.TextField(
        blank=True,
        verbose_name=_('Заметки')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    
    class Meta:
        db_table = 'calendar_eventattendance'
        verbose_name = _('Посещаемость')
        verbose_name_plural = _('Посещаемость')
        unique_together = ['schedule', 'participant']
        
    def __str__(self):
        return f"{self.participant.username} - {self.schedule.title}"


class CalendarShare(models.Model):
    """Поделиться календарем"""
    calendar = models.ForeignKey(
        Calendar,
        on_delete=models.CASCADE,
        related_name='shares',
        verbose_name=_('Календарь')
    )
    shared_with = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='shared_calendars',
        verbose_name=_('Поделиться с')
    )
    permission = models.CharField(
        max_length=20,
        choices=[
            ('read', _('Только чтение')),
            ('write', _('Чтение и запись')),
            ('admin', _('Полные права')),
        ],
        default='read',
        verbose_name=_('Права доступа')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    
    class Meta:
        db_table = 'calendar_calendarshare'
        verbose_name = _('Доступ к календарю')
        verbose_name_plural = _('Доступы к календарю')
        unique_together = ['calendar', 'shared_with']
        
    def __str__(self):
        return f"{self.calendar.name} - {self.shared_with.username}"
