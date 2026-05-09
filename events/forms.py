"""
Summary
-------
Формы мероприятий и заявок: создание/редактирование события, динамическая анкета участника
по требованиям (ApplicationRequirement), и валидации (время, формат, доступность аудиторий).
"""

from django import forms
from django.utils import timezone
from .models import Event, Category, Application, Building, Room, ApplicationRequirement, ApplicationData


def _datetime_local_value(dt):
    """Формат для input type=datetime-local: YYYY-MM-DDTHH:MM"""
    if not dt:
        return ''
    if timezone.is_naive(dt):
        return dt.strftime('%Y-%m-%dT%H:%M')
    return timezone.localtime(dt).strftime('%Y-%m-%dT%H:%M')


class EventForm(forms.ModelForm):
    format = forms.ChoiceField(
        choices=Event.FORMAT_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'format-field'})
    )
    
    building = forms.ModelChoiceField(
        queryset=Building.objects.filter(is_active=True),
        required=False,
        empty_label='Выберите здание',
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'building-field'})
    )
    
    room = forms.ModelChoiceField(
        queryset=Room.objects.filter(is_active=True),
        required=False,
        empty_label='Выберите аудиторию/зал',
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'room-field'})
    )
    
    class Meta:
        model = Event
        fields = [
            'title', 'short_description', 'description', 'image',
            'category', 'start_date', 'end_date', 'format',
            'building', 'room', 'online_link', 'online_platform',
            'location', 'max_participants', 'has_certificate', 'is_public',
            'is_time_limited', 'registration_closes_minutes',
            'stream_url', 'stream_platform', 'stream_start',
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название мероприятия'
            }),
            'short_description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Краткое описание (до 500 символов)'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': 'Подробное описание мероприятия'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'start_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'end_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'online_link': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://zoom.us/j/...'
            }),
            'online_platform': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Zoom, Microsoft Teams, YouTube'
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Дополнительная информация о месте'
            }),
            'max_participants': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'placeholder': 'Максимальное количество участников'
            }),
            'has_certificate': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'is_public': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'is_time_limited': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
                'id': 'id_is_time_limited'
            }),
            'registration_closes_minutes': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'placeholder': 'Минут до начала (пусто = до начала)'
            }),
            'stream_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://youtube.com/... или ссылка на трансляцию'
            }),
            'stream_platform': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'YouTube, Vimeo, Twitch'
            }),
            'stream_start': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].empty_label = 'Выберите категорию'
        
        self.fields['title'].required = True
        self.fields['short_description'].required = True
        self.fields['description'].required = True
        self.fields['category'].required = True
        self.fields['start_date'].required = True
        self.fields['end_date'].required = True
        self.fields['max_participants'].required = True
        
        self.fields['building'].required = False
        self.fields['room'].required = False
        self.fields['location'].required = False
        self.fields['online_link'].required = False
        self.fields['online_platform'].required = False
        
        self.fields['image'].required = False
        self.fields['registration_closes_minutes'].required = False
        self.fields['stream_url'].required = False
        self.fields['stream_platform'].required = False
        self.fields['stream_start'].required = False

        _dt_format = '%Y-%m-%dT%H:%M'
        self.fields['start_date'].widget.format = _dt_format
        self.fields['end_date'].widget.format = _dt_format
        self.fields['stream_start'].widget.format = _dt_format

        if self.instance and self.instance.pk:
            self.fields['format'].initial = self.instance.format
            self.fields['start_date'].initial = _datetime_local_value(self.instance.start_date)
            self.fields['end_date'].initial = _datetime_local_value(self.instance.end_date)
            if self.instance.stream_start:
                self.fields['stream_start'].initial = _datetime_local_value(self.instance.stream_start)
            building_qs = Building.objects.filter(is_active=True)
            if self.instance.building_id and not building_qs.filter(pk=self.instance.building_id).exists():
                building_qs = Building.objects.filter(pk=self.instance.building_id) | building_qs
            self.fields['building'].queryset = building_qs
            room_qs = Room.objects.filter(is_active=True)
            if self.instance.room_id and not room_qs.filter(pk=self.instance.room_id).exists():
                room_qs = Room.objects.filter(pk=self.instance.room_id) | room_qs
            self.fields['room'].queryset = room_qs
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        format_type = cleaned_data.get('format')
        building = cleaned_data.get('building')
        room = cleaned_data.get('room')
        location = cleaned_data.get('location')
        online_link = cleaned_data.get('online_link')
        
        if start_date and end_date:
            if end_date <= start_date:
                raise forms.ValidationError(
                    'Дата окончания должна быть позже даты начала'
                )
        
        if format_type == 'online' and not online_link:
            raise forms.ValidationError(
                'Для онлайн мероприятия необходимо указать ссылку'
            )
            
        if format_type == 'offline' and not (room or building or location):
            raise forms.ValidationError(
                'Для офлайн мероприятия необходимо указать место проведения'
            )
            
        if format_type == 'hybrid' and not (room or building) and not online_link:
            raise forms.ValidationError(
                'Для гибридного формата необходимо указать хотя бы одно место проведения или онлайн ссылку'
            )
        
        if room and start_date and end_date:
            if not room.is_available(start_date, end_date, exclude_event=self.instance):
                raise forms.ValidationError(
                    f'Комната {room.full_name} занята в указанное время другим мероприятием.'
                )
        max_participants = cleaned_data.get('max_participants')
        if room is not None and max_participants is not None and max_participants > room.capacity:
            raise forms.ValidationError(
                f'Вместимость комнаты {room.full_name} — {room.capacity} мест. Укажите не больше {room.capacity}.'
            )
        
        return cleaned_data


class RequirementInlineForm(forms.Form):
    """Одна строка требований к заявке (для формы создания/редактирования события)"""
    name = forms.CharField(required=False, max_length=200, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название поля'}))
    requirement_type = forms.ChoiceField(
        choices=ApplicationRequirement.REQUIREMENT_TYPES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2, 'placeholder': 'Описание'}))
    is_required = forms.BooleanField(required=False, initial=True, widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}))
    default_value = forms.CharField(required=False, max_length=500, widget=forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'По умолчанию'}))
    validation_rules = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2, 'placeholder': '{"min_length": 2, "max_length": 100}'})
    )
    options = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2, 'placeholder': 'Вариант 1\\nВариант 2'})
    )
    order = forms.IntegerField(required=False, initial=0, widget=forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'min': 0}))
    
    def clean_validation_rules(self):
        val = (self.cleaned_data.get('validation_rules') or '').strip()
        if not val:
            return {}
        import json
        try:
            return json.loads(val)
        except json.JSONDecodeError:
            raise forms.ValidationError('Некорректный JSON. Пример: {"min_length": 2, "max_length": 100}')
    
    def clean_options(self):
        val = self.cleaned_data.get('options', '')
        if not val:
            return []
        return [line.strip() for line in val.split('\n') if line.strip()]


def get_requirement_formset(extra=1):
    """По умолчанию один блок полей заявки; организатор может добавить ещё при редактировании."""
    return forms.formset_factory(RequirementInlineForm, extra=extra, can_delete=False)


class DynamicApplicationForm(forms.Form):
    """Динамическая форма заявки на основе требований мероприятия"""
    def __init__(self, event, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.event = event
        
        requirements = ApplicationRequirement.objects.filter(
            event=event, 
            is_active=True
        ).order_by('order', 'id')
        
        for requirement in requirements:
            field_name = f'requirement_{requirement.id}'
            
            if requirement.requirement_type == 'text':
                self.fields[field_name] = forms.CharField(
                    label=requirement.name,
                    required=requirement.is_required,
                    help_text=requirement.description,
                    widget=forms.TextInput(attrs={'class': 'form-control'}),
                    initial=requirement.default_value
                )
            elif requirement.requirement_type == 'textarea':
                self.fields[field_name] = forms.CharField(
                    label=requirement.name,
                    required=requirement.is_required,
                    help_text=requirement.description,
                    widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
                    initial=requirement.default_value
                )
            elif requirement.requirement_type == 'email':
                self.fields[field_name] = forms.EmailField(
                    label=requirement.name,
                    required=requirement.is_required,
                    help_text=requirement.description,
                    widget=forms.EmailInput(attrs={'class': 'form-control'}),
                    initial=requirement.default_value
                )
            elif requirement.requirement_type == 'phone':
                self.fields[field_name] = forms.CharField(
                    label=requirement.name,
                    required=requirement.is_required,
                    help_text=requirement.description,
                    widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+7 (999) 123-45-67'}),
                    initial=requirement.default_value
                )
            elif requirement.requirement_type == 'number':
                self.fields[field_name] = forms.IntegerField(
                    label=requirement.name,
                    required=requirement.is_required,
                    help_text=requirement.description,
                    widget=forms.NumberInput(attrs={'class': 'form-control'}),
                    initial=requirement.default_value
                )
            elif requirement.requirement_type == 'date':
                self.fields[field_name] = forms.DateField(
                    label=requirement.name,
                    required=requirement.is_required,
                    help_text=requirement.description,
                    widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
                    initial=requirement.default_value
                )
            elif requirement.requirement_type == 'file':
                self.fields[field_name] = forms.FileField(
                    label=requirement.name,
                    required=requirement.is_required,
                    help_text=requirement.description,
                    widget=forms.FileInput(attrs={'class': 'form-control'})
                )
            elif requirement.requirement_type == 'checkbox':
                self.fields[field_name] = forms.BooleanField(
                    label=requirement.name,
                    required=requirement.is_required,
                    help_text=requirement.description,
                    widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
                )
            elif requirement.requirement_type == 'radio':
                choices = [(opt, opt) for opt in requirement.options] if requirement.options else []
                self.fields[field_name] = forms.ChoiceField(
                    label=requirement.name,
                    required=requirement.is_required,
                    help_text=requirement.description,
                    choices=choices,
                    widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
                    initial=requirement.default_value
                )
            elif requirement.requirement_type == 'select':
                choices = [('', '---')] + [(opt, opt) for opt in requirement.options] if requirement.options else [('', '---')]
                self.fields[field_name] = forms.ChoiceField(
                    label=requirement.name,
                    required=requirement.is_required,
                    help_text=requirement.description,
                    choices=choices,
                    widget=forms.Select(attrs={'class': 'form-control'}),
                    initial=requirement.default_value
                )
            
            if requirement.validation_rules and isinstance(requirement.validation_rules, dict):
                self.add_validation_rules(field_name, requirement.validation_rules, requirement)
    
    def add_validation_rules(self, field_name, rules, requirement):
        """Добавляет правила валидации к полю (min_length, max_length, pattern)"""
        field = self.fields[field_name]
        
        if 'min_length' in rules:
            field.min_length = rules['min_length']
        if 'max_length' in rules:
            field.max_length = rules['max_length']
        if 'min_value' in rules:
            field.min_value = rules['min_value']
        if 'max_value' in rules:
            field.max_value = rules['max_value']
        if 'pattern' in rules:
            import re
            pattern = rules['pattern']
            msg = rules.get('pattern_message') or 'Неверный формат'
            def validator(value):
                if value and not re.match(pattern, value):
                    raise forms.ValidationError(msg)
            field.validators.append(validator)
    
    def save_application_data(self, application):
        """Сохраняет данные заявки в базу"""
        for field_name, value in self.cleaned_data.items():
            if not field_name.startswith('requirement_'):
                continue
            requirement_id = field_name.split('_')[1]
            requirement = ApplicationRequirement.objects.get(id=requirement_id)
            
            file_data = None
            if requirement.requirement_type == 'file' and value:
                file_data = value
                value = value.name
            else:
                value = str(value) if value is not None else ''
            
            ApplicationData.objects.update_or_create(
                application=application,
                requirement=requirement,
                defaults={'value': value, 'file_data': file_data}
            )


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['comment', 'ticket_type']
        widgets = {
            'comment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Опишите, почему вы хотите участвовать в этом мероприятии (необязательно)'
            }),
            'ticket_type': forms.HiddenInput(),
        }


class EventSearchForm(forms.Form):
    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Поиск мероприятий...'
        })
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        empty_label='Все категории',
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    date_filter = forms.ChoiceField(
        choices=[
            ('', 'Все даты'),
            ('today', 'Сегодня'),
            ('week', 'Эта неделя'),
            ('month', 'Этот месяц'),
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )


class ApplicationRequirementForm(forms.ModelForm):
    """Форма для создания и редактирования требований к заявкам"""
    class Meta:
        model = ApplicationRequirement
        fields = ['name', 'requirement_type', 'description', 'is_required', 'default_value', 'validation_rules', 'options', 'order']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название требования'
            }),
            'requirement_type': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Описание требования (необязательно)'
            }),
            'is_required': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'default_value': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Значение по умолчанию'
            }),
            'validation_rules': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Правила валидации в формате JSON\nПример: {"min_length": 5, "max_length": 100}'
            }),
            'options': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Варианты выбора (каждый с новой строки)\nПример:\nВариант 1\nВариант 2\nВариант 3'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'placeholder': 'Порядок отображения'
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['options'].help_text = 'Используется для полей "Выбор одного варианта" и "Выпадающий список". Каждый вариант с новой строки.'
        self.fields['validation_rules'].help_text = 'Правила валидации в формате JSON. Например: {"min_length": 5, "max_length": 100}'
        if self.instance and self.instance.pk:
            if self.instance.options:
                opts = self.instance.options
                self.initial['options'] = '\n'.join(opts) if isinstance(opts, list) else str(opts)
            if self.instance.validation_rules and isinstance(self.instance.validation_rules, dict):
                import json
                self.initial['validation_rules'] = json.dumps(self.instance.validation_rules, ensure_ascii=False, indent=2)
    
    def clean_validation_rules(self):
        val = self.cleaned_data.get('validation_rules')
        if not val or not str(val).strip():
            return {}
        if isinstance(val, dict):
            return val
        try:
            import json
            return json.loads(val)
        except json.JSONDecodeError:
            raise forms.ValidationError('Некорректный формат JSON. Используйте формат: {"min_length": 5, "max_length": 100}')
    
    def clean_options(self):
        options = self.cleaned_data.get('options')
        if options:
            options_list = [line.strip() for line in options.split('\n') if line.strip()]
            return options_list
        return []
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        if instance.options and isinstance(instance.options, str):
            instance.options = [line.strip() for line in instance.options.split('\n') if line.strip()]
        if commit:
            instance.save()
        return instance
