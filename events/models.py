from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.urls import reverse
from django.utils import timezone
import json


class Building(models.Model):
    """Здание для проведения мероприятий"""
    name = models.CharField(max_length=200, verbose_name=_('Название здания'))
    description = models.TextField(blank=True, verbose_name=_('Описание'))
    address = models.CharField(max_length=500, verbose_name=_('Адрес'))
    image = models.ImageField(upload_to='buildings/', verbose_name=_('Изображение здания'), blank=True, null=True)
    is_active = models.BooleanField(default=True, verbose_name=_('Активно'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Дата создания'))
    
    class Meta:
        verbose_name = _('Здание')
        verbose_name_plural = _('Здания')
        ordering = ['name']
        
    def __str__(self):
        return f"{self.name} ({self.address})"
    
    def get_available_rooms(self, start_time, end_time, exclude_event=None):
        """Получить доступные комнаты в указанное время"""
        occupied_rooms = Room.objects.filter(
            events__start_date__lt=end_time,
            events__end_date__gt=start_time,
            events__status__in=['published', 'ongoing']
        )
        
        if exclude_event:
            occupied_rooms = occupied_rooms.exclude(events=exclude_event)
        
        return self.rooms.filter(is_active=True).exclude(
            id__in=occupied_rooms.values_list('id', flat=True)
        )


class Room(models.Model):
    """Аудитория/зал в здании"""
    building = models.ForeignKey(
        Building, 
        on_delete=models.CASCADE, 
        related_name='rooms',
        null=True,
        blank=True,
        verbose_name=_('Здание')
    )
    name = models.CharField(max_length=100, verbose_name=_('Название аудитории/зала'))
    description = models.TextField(blank=True, verbose_name=_('Описание'))
    capacity = models.PositiveIntegerField(verbose_name=_('Вместимость'))
    floor = models.CharField(max_length=50, blank=True, verbose_name=_('Этаж'))
    image = models.ImageField(
        upload_to='rooms/', 
        blank=True, 
        verbose_name=_('Изображение аудитории')
    )
    has_projector = models.BooleanField(default=True, verbose_name=_('Есть проектор'))
    has_wifi = models.BooleanField(default=True, verbose_name=_('Есть Wi-Fi'))
    has_computers = models.BooleanField(default=False, verbose_name=_('Есть компьютеры'))
    is_active = models.BooleanField(default=True, verbose_name=_('Активно'))
    
    class Meta:
        verbose_name = _('Аудитория/зал')
        verbose_name_plural = _('Аудитории/залы')
        ordering = ['building', 'name']
        
    def __str__(self):
        return f"{self.building.name} - {self.name}"
    
    @property
    def full_name(self):
        return f"{self.building.name} - {self.name}"
    
    def is_available(self, start_time, end_time, exclude_event=None):
        """Проверить доступность комнаты в указанное время (одна комната — одно мероприятие в один момент)."""
        conflicts = self.events.filter(
            start_date__lt=end_time,
            end_date__gt=start_time,
        )
        if exclude_event:
            conflicts = conflicts.exclude(pk=exclude_event.pk)
        return not conflicts.exists()


class ApplicationRequirement(models.Model):
    """Требования к заявке на мероприятие"""
    REQUIREMENT_TYPES = [
        ('text', 'Текстовое поле'),
        ('textarea', 'Область текста'),
        ('email', 'Email'),
        ('phone', 'Телефон'),
        ('number', 'Число'),
        ('date', 'Дата'),
        ('file', 'Файл'),
        ('checkbox', 'Галочка'),
        ('radio', 'Выбор одного варианта'),
        ('select', 'Выпадающий список'),
    ]
    
    event = models.ForeignKey(
        'Event',
        on_delete=models.CASCADE,
        related_name='application_requirements',
        verbose_name=_('Мероприятие')
    )
    name = models.CharField(max_length=200, verbose_name=_('Название требования'))
    requirement_type = models.CharField(
        max_length=20,
        choices=REQUIREMENT_TYPES,
        verbose_name=_('Тип требования')
    )
    description = models.TextField(blank=True, verbose_name=_('Описание'))
    is_required = models.BooleanField(default=True, verbose_name=_('Обязательное поле'))
    default_value = models.TextField(blank=True, verbose_name=_('Значение по умолчанию'))
    validation_rules = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('Правила валидации'),
        help_text=_('JSON с правилами валидации (min_length, max_length, pattern и т.д.)')
    )
    options = models.JSONField(
        default=list,
        blank=True,
        verbose_name=_('Варианты выбора'),
        help_text=_('Список вариантов для radio и select полей')
    )
    order = models.PositiveIntegerField(default=0, verbose_name=_('Порядок отображения'))
    is_active = models.BooleanField(default=True, verbose_name=_('Активно'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Дата создания'))
    
    class Meta:
        verbose_name = _('Требование к заявке')
        verbose_name_plural = _('Требования к заявкам')
        ordering = ['order', 'id']
        
    def __str__(self):
        return f"{self.event.title} - {self.name}"


class ApplicationData(models.Model):
    """Данные заявки участника"""
    application = models.ForeignKey(
        'Application',
        on_delete=models.CASCADE,
        related_name='custom_data',
        verbose_name=_('Заявка')
    )
    requirement = models.ForeignKey(
        ApplicationRequirement,
        on_delete=models.CASCADE,
        verbose_name=_('Требование')
    )
    value = models.TextField(verbose_name=_('Значение'))
    file_data = models.FileField(
        upload_to='application_files/',
        blank=True,
        null=True,
        verbose_name=_('Файл')
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Дата создания'))
    
    class Meta:
        verbose_name = _('Данные заявки')
        verbose_name_plural = _('Данные заявок')
        unique_together = ['application', 'requirement']
        
    def __str__(self):
        return f"{self.application.participant.username} - {self.requirement.name}"


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name=_('Название категории'))
    description = models.TextField(blank=True, verbose_name=_('Описание'))
    
    class Meta:
        verbose_name = _('Категория')
        verbose_name_plural = _('Категории')
        
    def __str__(self):
        return self.name


class Event(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Черновик'),
        ('published', 'Опубликовано'),
        ('ongoing', 'Идёт'),
        ('completed', 'Завершено'),
        ('cancelled', 'Отменено'),
    ]
    
    FORMAT_CHOICES = [
        ('offline', 'Очно'),
        ('online', 'Онлайн'),
        ('hybrid', 'Гибридный формат'),
    ]
    
    title = models.CharField(max_length=200, verbose_name=_('Название'))
    description = models.TextField(verbose_name=_('Описание'))
    short_description = models.CharField(max_length=500, verbose_name=_('Краткое описание'))
    image = models.ImageField(upload_to='events/', verbose_name=_('Изображение'), blank=True, null=True)
    category = models.ForeignKey(
        Category, 
        on_delete=models.SET_NULL, 
        null=True, 
        verbose_name=_('Категория')
    )
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        verbose_name=_('Организатор')
    )
    start_date = models.DateTimeField(verbose_name=_('Дата начала'))
    end_date = models.DateTimeField(verbose_name=_('Дата окончания'))
    
    format = models.CharField(
        max_length=20,
        choices=FORMAT_CHOICES,
        default='offline',
        verbose_name=_('Формат мероприятия')
    )
    
    building = models.ForeignKey(
        Building,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_('Здание')
    )
    room = models.ForeignKey(
        Room,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='events',
        verbose_name=_('Аудитория/зал')
    )
    
    online_link = models.URLField(
        blank=True,
        verbose_name=_('Ссылка на онлайн мероприятие'),
        help_text=_('Ссылка на Zoom, Teams, YouTube и т.д.')
    )
    online_platform = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_('Онлайн платформа'),
        help_text=_('Например: Zoom, Microsoft Teams, YouTube')
    )
    
    location = models.CharField(
        max_length=500, 
        blank=True,
        verbose_name=_('Место проведения/дополнительная информация')
    )
    max_participants = models.PositiveIntegerField(
        verbose_name=_('Максимальное количество участников')
    )
    current_participants = models.PositiveIntegerField(
        default=0,
        verbose_name=_('Текущее количество участников')
    )
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='draft',
        verbose_name=_('Статус')
    )
    has_certificate = models.BooleanField(
        default=False,
        verbose_name=_('Предусмотрен сертификат')
    )
    is_public = models.BooleanField(
        default=True,
        verbose_name=_('Публичное мероприятие')
    )
    
    is_time_limited = models.BooleanField(
        default=False,
        verbose_name=_('Событие с ограниченным временем (хакатон)')
    )
    registration_closes_minutes = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name=_('Закрыть регистрацию за N минут до начала')
    )
    
    stream_url = models.URLField(
        blank=True,
        verbose_name=_('Ссылка на трансляцию'),
        help_text=_('YouTube, Vimeo, Twitch или другая платформа')
    )
    stream_platform = models.CharField(
        max_length=50,
        blank=True,
        verbose_name=_('Платформа трансляции')
    )
    stream_start = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Начало трансляции (если отличается от события)')
    )
    
    ticket_types = models.JSONField(
        default=list,
        blank=True,
        verbose_name=_('Типы участия'),
        help_text=_('Список вариантов: например ["Участие", "Слушатель"]')
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Дата создания'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('Дата обновления'))
    
    class Meta:
        verbose_name = _('Мероприятие')
        verbose_name_plural = _('Мероприятия')
        ordering = ['-start_date']
        
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('events:detail', kwargs={'pk': self.pk})
    
    @property
    def is_full(self):
        return self.current_participants >= self.max_participants
    
    @property
    def can_register(self):
        """Проверка возможности записи на мероприятие"""
        now = timezone.now()
        if self.end_date < now:
            return False
        if self.start_date <= now <= self.end_date:
            return False
        if self.status != 'published' or self.is_full or self.start_date <= now:
            return False
        if self.registration_closes_minutes is not None:
            from datetime import timedelta
            closes_at = self.start_date - timedelta(minutes=self.registration_closes_minutes)
            if now >= closes_at:
                return False
        return True
    
    @property
    def timer_state(self):
        """Состояние таймера: 'before' | 'during' | 'after'"""
        now = timezone.now()
        if now < self.start_date:
            return 'before'
        if self.start_date <= now <= self.end_date:
            return 'during'
        return 'after'
    
    @property
    def has_stream(self):
        return bool(self.stream_url and self.stream_url.strip())
    
    def get_stream_embed_url(self):
        """Возвращает URL для iframe (YouTube) или None"""
        if not self.stream_url:
            return None
        url = self.stream_url.strip()
        if 'youtube.com/watch' in url:
            from urllib.parse import parse_qs, urlparse
            qs = urlparse(url).query
            vid = parse_qs(qs).get('v', [None])[0]
            return f'https://www.youtube.com/embed/{vid}' if vid else None
        if 'youtu.be/' in url:
            vid = url.split('youtu.be/')[-1].split('?')[0]
            return f'https://www.youtube.com/embed/{vid}' if vid else None
        return None
    
    def get_ticket_types_display(self):
        """Список типов участия для выбора в заявке"""
        if self.ticket_types and isinstance(self.ticket_types, list):
            return self.ticket_types
        return [_('Участие')]
    
    @property
    def average_rating(self):
        """Средний рейтинг мероприятия"""
        ratings = self.rating_set.all()
        if ratings:
            return sum(rating.rating for rating in ratings) / len(ratings)
        return 0
    
    @property
    def total_ratings(self):
        """Общее количество оценок"""
        return self.rating_set.count()
    
    @property
    def full_location(self):
        """Полное описание места проведения"""
        parts = []
        
        if self.format == 'online':
            parts.append(f"Онлайн: {self.online_platform or 'Платформа'}")
            if self.online_link:
                parts.append(self.online_link)
        elif self.format == 'hybrid':
            parts.append("Гибридный формат")
            if self.room:
                parts.append(f"Очно: {self.room.full_name}")
            if self.online_link:
                parts.append(f"Онлайн: {self.online_platform or 'Платформа'}")
        else:
            if self.room:
                parts.append(self.room.full_name)
            elif self.building:
                parts.append(str(self.building))
        
        if self.location:
            parts.append(self.location)
            
        return ', '.join(parts) if parts else 'Место не указано'
    
    def get_location_image(self):
        """Получить изображение места проведения"""
        if self.room and self.room.image:
            return self.room.image.url
        elif self.building:
            return self.building.image.url
        elif self.image:
            return self.image.url
        return None
    
    def is_room_available(self, room, start_time=None, end_time=None):
        """Проверить доступность комнаты для мероприятия"""
        if not start_time:
            start_time = self.start_date
        if not end_time:
            end_time = self.end_date
            
        return room.is_available(start_time, end_time, exclude_event=self)
    
    def get_available_rooms(self, building=None):
        """Получить доступные комнаты для мероприятия"""
        if building:
            rooms = building.rooms.filter(is_active=True)
        else:
            rooms = Room.objects.filter(is_active=True)
            
        available_rooms = []
        for room in rooms:
            if self.is_room_available(room):
                available_rooms.append(room)
                
        return available_rooms
    
    def clean(self):
        """Валидация мероприятия"""
        from django.core.exceptions import ValidationError
        
        if self.format == 'online' and not self.online_link:
            raise ValidationError({
                'online_link': 'Для онлайн мероприятия необходимо указать ссылку'
            })
            
        if self.format == 'offline' and not (self.room or self.building or self.location):
            raise ValidationError({
                'location': 'Для офлайн мероприятия необходимо указать место проведения'
            })
            
        if self.format == 'hybrid' and not (self.room or self.building) and not self.online_link:
            raise ValidationError({
                'format': 'Для гибридного формата необходимо указать хотя бы одно место проведения или онлайн ссылку'
            })
        
        if self.room and not self.is_room_available(self.room):
            raise ValidationError({
                'room': f'Комната {self.room.full_name} занята в указанное время другим мероприятием.'
            })
        if self.room and self.max_participants is not None and self.max_participants > self.room.capacity:
            raise ValidationError({
                'max_participants': f'Вместимость комнаты {self.room.full_name} — {self.room.capacity} мест. Укажите не больше {self.room.capacity}.'
            })


class Application(models.Model):
    STATUS_CHOICES = [
        ('pending', _('Ожидает рассмотрения')),
        ('accepted', _('Принята')),
        ('rejected', _('Отклонена')),
        ('cancelled', _('Отменена')),
    ]
    
    event = models.ForeignKey(
        Event, 
        on_delete=models.CASCADE, 
        verbose_name=_('Мероприятие')
    )
    participant = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        verbose_name=_('Участник')
    )
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='pending',
        verbose_name=_('Статус')
    )
    comment = models.TextField(
        blank=True, 
        verbose_name=_('Комментарий участника')
    )
    ticket_type = models.CharField(
        max_length=100,
        blank=True,
        verbose_name=_('Тип участия'),
        help_text=_('Выбранный тип участия при подаче заявки')
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Дата подачи'))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_('Дата обновления'))
    
    class Meta:
        verbose_name = _('Заявка')
        verbose_name_plural = _('Заявки')
        unique_together = ['event', 'participant']
        
    def __str__(self):
        return f"{self.participant.username} - {self.event.title}"


class Rating(models.Model):
    event = models.ForeignKey(
        Event, 
        on_delete=models.CASCADE, 
        verbose_name=_('Мероприятие')
    )
    participant = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        verbose_name=_('Участник')
    )
    rating = models.IntegerField(
        choices=[(i, i) for i in range(1, 6)],
        verbose_name=_('Оценка')
    )
    comment = models.TextField(
        blank=True, 
        verbose_name=_('Комментарий')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Дата создания')
    )
    
    class Meta:
        verbose_name = _('Рейтинг')
        verbose_name_plural = _('Рейтинги')
        unique_together = ['event', 'participant']
        
    def __str__(self):
        return f"{self.participant.username} - {self.event.title} - {self.rating}"


class Review(models.Model):
    event = models.ForeignKey(
        Event, 
        on_delete=models.CASCADE, 
        verbose_name=_('Мероприятие')
    )
    participant = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        verbose_name=_('Участник')
    )
    title = models.CharField(
        max_length=200,
        verbose_name=_('Заголовок отзыва')
    )
    content = models.TextField(
        verbose_name=_('Содержание отзыва')
    )
    is_public = models.BooleanField(
        default=True,
        verbose_name=_('Публичный')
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
        verbose_name = _('Отзыв')
        verbose_name_plural = _('Отзывы')
        unique_together = ['event', 'participant']
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.participant.username} - {self.title}"


class ApplicationChatMessage(models.Model):
    """Сообщение в чате по заявке (организатор <-> участник)."""
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='chat_messages',
        verbose_name=_('Заявка')
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_application_messages',
        verbose_name=_('Отправитель')
    )
    message = models.TextField(verbose_name=_('Сообщение'))
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_('Дата отправки'))
    is_read = models.BooleanField(default=False, verbose_name=_('Прочитано'))

    class Meta:
        verbose_name = _('Сообщение чата по заявке')
        verbose_name_plural = _('Сообщения чата по заявкам')
        ordering = ['created_at']

    def __str__(self):
        return f"Чат {self.application_id}: {self.sender.username}"
