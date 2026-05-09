"""
Summary
-------
Формы для создания/редактирования шаблона сертификата и элементов текста.
Ограничение списка мероприятий (event queryset) задаётся во view по правам организатора.
"""

from django import forms
from django.utils.translation import gettext_lazy as _
from .models import CertificateTemplate
from events.models import Event


class CertificateTemplateForm(forms.ModelForm):
    """Поле event задаётся в view (queryset организатора)."""
    event = forms.ModelChoiceField(
        queryset=Event.objects.none(),
        required=False,
        label=_('Мероприятие'),
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text=_('Выберите мероприятие, для которого создаётся шаблон'),
        empty_label=_('— Выберите мероприятие —'),
    )

    class Meta:
        model = CertificateTemplate
        fields = [
            'event', 'name', 'background_image', 'orientation', 'width', 'height',
            'show_participant_photo', 'photo_x', 'photo_y', 'photo_width', 'photo_height'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название шаблона'
            }),
            'background_image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'orientation': forms.Select(attrs={'class': 'form-control'}),
            'width': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 400,
                'max': 2000
            }),
            'height': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 300,
                'max': 1500
            }),
            'show_participant_photo': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'photo_x': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0
            }),
            'photo_y': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0
            }),
            'photo_width': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 50,
                'max': 500
            }),
            'photo_height': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 50,
                'max': 500
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and getattr(self.instance, 'background_image', None):
            self.fields['background_image'].required = False


class TextElementForm(forms.Form):
    text = forms.CharField(
        max_length=500,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Текст элемента'
        })
    )
    x = forms.IntegerField(
        min_value=0,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    y = forms.IntegerField(
        min_value=0,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    font_size = forms.IntegerField(
        initial=16,
        min_value=8,
        max_value=72,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    font_color = forms.CharField(
        initial='#000000',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'type': 'color'
        })
    )
    font_weight = forms.ChoiceField(
        choices=[
            ('normal', 'Обычный'),
            ('bold', 'Жирный'),
        ],
        initial='normal',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    text_align = forms.ChoiceField(
        choices=[
            ('left', 'По левому краю'),
            ('center', 'По центру'),
            ('right', 'По правому краю'),
        ],
        initial='center',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
