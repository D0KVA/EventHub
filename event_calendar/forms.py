from django import forms
from django.utils.translation import gettext_lazy as _
from .models import Calendar, EventSchedule


class CalendarForm(forms.ModelForm):
    class Meta:
        model = Calendar
        fields = ['name', 'color', 'is_public']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название календаря'
            }),
            'color': forms.TextInput(attrs={
                'class': 'form-control',
                'type': 'color'
            }),
            'is_public': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }


class EventScheduleForm(forms.ModelForm):
    class Meta:
        model = EventSchedule
        fields = ['title', 'description', 'start_time', 'end_time',
                  'location', 'speaker', 'max_participants', 'is_required']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Описание'
            }),
            'start_time': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'end_time': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Место проведения'
            }),
            'speaker': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Спикер'
            }),
            'max_participants': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'placeholder': 'Максимум участников'
            }),
            'is_required': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')

        if start_time and end_time:
            if start_time >= end_time:
                raise forms.ValidationError(_('Время окончания должно быть позже времени начала'))

        return cleaned_data


class CalendarShareForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email пользователя'
        })
    )
    permission = forms.ChoiceField(
        choices=[
            ('read', _('Только чтение')),
            ('write', _('Чтение и запись')),
            ('admin', _('Полные права')),
        ],
        initial='read',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
