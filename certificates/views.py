"""
Summary
-------
Функционал сертификатов: конструктор шаблонов (фон/размер/элементы текста/фото),
предпросмотр и генерация PDF, выдача сертификатов по заявкам.
"""

import io
import json
import os
import uuid

from PIL import Image
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from reportlab.lib.colors import Color
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from events.models import Application, Event
from .forms import CertificateTemplateForm, TextElementForm
from .models import Certificate, CertificateTemplate


_CERT_FONT_CACHE = None

def _get_certificate_fonts():
    """Регистрирует и возвращает (font_regular, font_bold) с поддержкой кириллицы."""
    global _CERT_FONT_CACHE
    if _CERT_FONT_CACHE is not None:
        return _CERT_FONT_CACHE
    base_dir = str(getattr(settings, 'BASE_DIR', ''))
    win_dir = os.environ.get('WINDIR', 'C:\\Windows')
    win_fonts = os.path.join(win_dir, 'Fonts')
    candidates_regular = [
        os.path.join(win_fonts, 'arial.ttf'),
        os.path.join(win_fonts, 'Arial.ttf'),
        os.path.join(base_dir, 'certificates', 'fonts', 'DejaVuSans.ttf'),
        os.path.join(base_dir, 'static', 'fonts', 'DejaVuSans.ttf'),
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
    ]
    candidates_bold = [
        os.path.join(win_fonts, 'arialbd.ttf'),
        os.path.join(win_fonts, 'Arial Bold.ttf'),
        os.path.join(base_dir, 'certificates', 'fonts', 'DejaVuSans-Bold.ttf'),
        os.path.join(base_dir, 'static', 'fonts', 'DejaVuSans-Bold.ttf'),
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
    ]
    font_regular = 'Helvetica'
    font_bold = 'Helvetica-Bold'
    for path in candidates_regular:
        if path and os.path.isfile(path):
            try:
                pdfmetrics.registerFont(TTFont('CertRegular', path))
                font_regular = 'CertRegular'
                break
            except Exception:
                continue
    for path in candidates_bold:
        if path and os.path.isfile(path):
            try:
                pdfmetrics.registerFont(TTFont('CertBold', path))
                font_bold = 'CertBold'
                break
            except Exception:
                continue
    if font_regular == 'Helvetica' and font_bold != 'Helvetica-Bold':
        font_bold = font_regular
    elif font_bold == 'Helvetica-Bold' and font_regular != 'Helvetica':
        font_bold = font_regular
    _CERT_FONT_CACHE = (font_regular, font_bold)
    return _CERT_FONT_CACHE


def _pdf_text(text):
    """Нормализует строку для вывода в PDF: всегда str, UTF-8, без битых символов."""
    if text is None:
        return ''
    if isinstance(text, bytes):
        try:
            text = text.decode('utf-8', errors='replace')
        except Exception:
            text = ''
    text = str(text).replace('\ufffd', '').strip()
    return text or ''


@login_required
def certificate_list(request):
    """Список сертификатов пользователя и (для организатора) мероприятия с шаблонами — где выдать сертификаты"""
    certificates = Certificate.objects.filter(participant=request.user).select_related('event').order_by('-generated_at')
    templates_with_events = []
    if getattr(request.user, 'is_organizer', False) or request.user.is_staff:
        templates_with_events = list(
            CertificateTemplate.objects.select_related('event').filter(
                event__organizer=request.user
            ).order_by('-event__start_date')
        )
    return render(request, 'certificates/list.html', {
        'certificates': certificates,
        'templates_with_events': templates_with_events,
        'now': timezone.now(),
    })


def _organizer_events(user):
    """Мероприятия, к которым пользователь имеет доступ как организатор."""
    if getattr(user, 'is_admin', False):
        return Event.objects.all().order_by('-start_date')
    return Event.objects.filter(organizer=user).order_by('-start_date')


@login_required
def certificate_builder(request, event_id=None):
    """Конструктор шаблонов сертификатов. Мероприятие задаётся в URL или выбирается в форме."""
    event = None
    template = None
    organizer_events = _organizer_events(request.user)

    if event_id:
        event = get_object_or_404(Event, pk=event_id)
        if not (request.user == event.organizer or request.user.is_admin):
            messages.error(request, 'У вас нет доступа к этому мероприятию')
            return redirect('events:organizer_dashboard')
        template = CertificateTemplate.objects.filter(event=event).first()

    if request.method == 'POST':
        if not event and not request.POST.get('event'):
            messages.error(request, 'Выберите мероприятие для шаблона.')
            form = CertificateTemplateForm(request.POST, request.FILES)
            form.fields['event'].queryset = organizer_events
            context = {
                'form': form,
                'event': None,
                'template': None,
                'text_elements': [],
                'organizer_events': organizer_events,
            }
            return render(request, 'certificates/builder.html', context)

        if not event:
            try:
                event = Event.objects.get(pk=request.POST.get('event'))
                if not (request.user == event.organizer or request.user.is_admin):
                    messages.error(request, 'Нет доступа к этому мероприятию')
                    return redirect('certificates:builder')
                template = CertificateTemplate.objects.filter(event=event).first()
            except (Event.DoesNotExist, ValueError):
                messages.error(request, 'Укажите корректное мероприятие.')
                return redirect('certificates:builder')

        if template:
            form = CertificateTemplateForm(request.POST, request.FILES, instance=template)
        else:
            form = CertificateTemplateForm(request.POST, request.FILES)

        form.fields['event'].queryset = organizer_events
        if form.is_valid():
            template = form.save(commit=False)
            template.event = event
            if not request.FILES.get('background_image') and template.pk:
                try:
                    existing = CertificateTemplate.objects.get(pk=template.pk)
                    if existing.background_image:
                        template.background_image = existing.background_image
                except CertificateTemplate.DoesNotExist:
                    pass
            template.save()
            text_elements = request.POST.get('text_elements', '{}')
            try:
                template.text_elements = json.loads(text_elements)
            except (TypeError, ValueError):
                template.text_elements = {}
            template.save()
            messages.success(request, 'Шаблон сертификата сохранён!')
            return redirect('certificates:builder', event_id=template.event.pk)
    else:
        if template:
            form = CertificateTemplateForm(instance=template)
            form.fields['event'].queryset = organizer_events
            form.initial['event'] = event
        else:
            form = CertificateTemplateForm()
            form.fields['event'].queryset = organizer_events
            if event:
                form.initial['event'] = event

    raw_elements = template.get_text_elements() if template else {}
    if isinstance(raw_elements, dict):
        text_elements_list = list(raw_elements.values())
    else:
        text_elements_list = raw_elements if isinstance(raw_elements, list) else []

    context = {
        'form': form,
        'event': event,
        'template': template,
        'text_elements': text_elements_list,
        'organizer_events': organizer_events,
    }
    return render(request, 'certificates/builder.html', context)


@login_required
def preview_certificate(request, template_id):
    """Предпросмотр сертификата"""
    template = get_object_or_404(CertificateTemplate, pk=template_id)
    
    if not (request.user == template.event.organizer or request.user.is_admin):
        return JsonResponse({'error': 'Доступ запрещен'}, status=403)
    
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=(template.width, template.height))
    
    if template.background_image:
        try:
            img_path = template.background_image.path
            img = ImageReader(img_path)
            p.drawImage(img, 0, 0, width=template.width, height=template.height)
        except:
            pass
    
    text_elements = template.get_text_elements()
    elements_iter = list(text_elements.items()) if isinstance(text_elements, dict) else list(enumerate(text_elements))
    font_reg, font_bld = _get_certificate_fonts()
    for element_id, element in elements_iter:
        text = _pdf_text(element.get('text', 'Пример текста'))
        canvas_x = element.get('x', 50)
        canvas_y = element.get('y', template.height - 50)
        font_size = element.get('font_size', 16)
        font_color = element.get('font_color') or element.get('color', '#000000')
        font_weight = element.get('font_weight', 'normal')
        text_align = element.get('text_align', 'center')
        
        font_name = font_bld if font_weight == 'bold' else font_reg
        p.setFont(font_name, font_size)
        
        if font_color and str(font_color).startswith('#'):
            fc = str(font_color)
            r = int(fc[1:3], 16) / 255.0
            g = int(fc[3:5], 16) / 255.0
            b = int(fc[5:7], 16) / 255.0
            p.setFillColor(Color(r, g, b))
        
        pdf_y = template.height - canvas_y - font_size * 0.8
        x = canvas_x
        if text:
            text_width = pdfmetrics.stringWidth(text, font_name, font_size)
            if text_align == 'center':
                x = canvas_x - text_width / 2
            elif text_align == 'right':
                x = canvas_x - text_width
            p.drawString(x, pdf_y, text)
    
    p.showPage()
    p.save()
    
    buffer.seek(0)
    return HttpResponse(buffer.getvalue(), content_type='application/pdf')


@login_required
def download_certificate(request, pk):
    """Скачивание сертификата участником или организатором"""
    certificate = get_object_or_404(Certificate, pk=pk)
    
    is_owner = request.user == certificate.participant
    is_organizer = request.user == certificate.event.organizer
    if not (is_owner or is_organizer or request.user.is_admin):
        messages.error(request, 'У вас нет доступа к этому сертификату')
        return redirect('events:home')
    
    if is_owner and not (is_organizer or request.user.is_admin):
        if certificate.event.end_date > timezone.now():
            messages.warning(
                request,
                f'Сертификат будет доступен для скачивания после окончания мероприятия ({certificate.event.end_date.strftime("%d.%m.%Y %H:%M")}).'
            )
            return redirect('events:detail', pk=certificate.event.pk)
    
    template = certificate.template
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=(template.width, template.height))
    
    if template.background_image:
        try:
            img_path = template.background_image.path
            img = ImageReader(img_path)
            p.drawImage(img, 0, 0, width=template.width, height=template.height)
        except:
            pass
    
    if template.show_participant_photo and certificate.participant.avatar:
        try:
            avatar_path = certificate.participant.avatar.path
            avatar_img = ImageReader(avatar_path)
            photo_pdf_y = template.height - template.photo_y - template.photo_height
            p.drawImage(
                avatar_img,
                template.photo_x,
                photo_pdf_y,
                width=template.photo_width,
                height=template.photo_height,
                preserveAspectRatio=True
            )
        except Exception:
            pass
    
    text_elements = template.get_text_elements()
    elements_iter = list(text_elements.items()) if isinstance(text_elements, dict) else list(enumerate(text_elements))
    font_reg, font_bld = _get_certificate_fonts()
    participant_name = _pdf_text(certificate.participant.get_full_name() or certificate.participant.username)
    event_title = _pdf_text(certificate.event.title)
    event_date_str = certificate.event.start_date.strftime('%d.%m.%Y') if certificate.event.start_date else ''
    cert_number = _pdf_text(certificate.certificate_number)
    for element_id, element in elements_iter:
        text = _pdf_text(element.get('text', ''))
        text = text.replace('{name}', participant_name)
        text = text.replace('{event_name}', event_title)
        text = text.replace('{event_date}', event_date_str)
        text = text.replace('{certificate_number}', cert_number)
        
        canvas_x = element.get('x', 50)
        canvas_y = element.get('y', template.height - 50)
        font_size = element.get('font_size', 16)
        font_color = element.get('font_color') or element.get('color', '#000000')
        font_weight = element.get('font_weight', 'normal')
        text_align = element.get('text_align', 'center')
        
        font_name = font_bld if font_weight == 'bold' else font_reg
        p.setFont(font_name, font_size)
        
        if font_color and str(font_color).startswith('#'):
            fc = str(font_color)
            r = int(fc[1:3], 16) / 255.0
            g = int(fc[3:5], 16) / 255.0
            b = int(fc[5:7], 16) / 255.0
            p.setFillColor(Color(r, g, b))
        
        pdf_y = template.height - canvas_y - font_size * 0.8
        x = canvas_x
        if text:
            text_width = pdfmetrics.stringWidth(text, font_name, font_size)
            if text_align == 'center':
                x = canvas_x - text_width / 2
            elif text_align == 'right':
                x = canvas_x - text_width
            p.drawString(x, pdf_y, text)
    
    p.showPage()
    p.save()
    
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="certificate_{certificate.certificate_number}.pdf"'
    return response


@login_required
def generate_certificate(request, application_id):
    """Генерация сертификата для участника"""
    application = get_object_or_404(Application, pk=application_id)
    
    if not (request.user == application.event.organizer or request.user.is_admin):
        messages.error(request, 'У вас нет прав для генерации сертификата')
        return redirect('events:manage_applications', pk=application.event.pk)
    
    template = CertificateTemplate.objects.filter(event=application.event).first()
    if not template:
        messages.error(request, 'Сначала создайте шаблон сертификата')
        return redirect('certificates:builder', event_id=application.event.pk)
    
    existing_certificate = Certificate.objects.filter(
        event=application.event,
        participant=application.participant
    ).first()
    
    if existing_certificate:
        messages.warning(request, 'Сертификат уже был сгенерирован')
        return redirect('certificates:download', pk=existing_certificate.pk)
    
    certificate_number = f"CERT-{application.event.pk}-{application.participant.pk}-{timezone.now().strftime('%Y%m%d')}"
    
    certificate = Certificate.objects.create(
        event=application.event,
        participant=application.participant,
        template=template,
        certificate_number=certificate_number,
        generated_at=timezone.now()
    )
    
    messages.success(request, f'Сертификат {certificate_number} успешно сгенерирован!')
    return redirect('certificates:download', pk=certificate.pk)


@login_required
def download_my_certificate(request, event_id):
    """Скачивание своего сертификата по мероприятию (с ленивой генерацией)"""
    event = get_object_or_404(Event, pk=event_id)
    
    if not event.has_certificate:
        messages.error(request, 'Для этого мероприятия не предусмотрен сертификат.')
        return redirect('events:detail', pk=event.pk)
    
    application = Application.objects.filter(
        event=event, participant=request.user, status='accepted'
    ).first()
    if not application:
        messages.error(request, 'У вас нет принятой заявки на это мероприятие.')
        return redirect('events:detail', pk=event.pk)
    
    template = CertificateTemplate.objects.filter(event=event).first()
    if not template:
        messages.warning(
            request,
            'Ожидайте создания шаблона сертификата организатором. Скачивание будет доступно после появления шаблона.'
        )
        return redirect('events:detail', pk=event.pk)
    
    if event.end_date > timezone.now():
        messages.warning(
            request,
            f'Сертификат будет доступен для скачивания после окончания мероприятия ({event.end_date.strftime("%d.%m.%Y %H:%M")}).'
        )
        return redirect('events:detail', pk=event.pk)
    
    certificate = Certificate.objects.filter(
        event=event, participant=request.user
    ).first()
    
    if not certificate:
        certificate_number = f"CERT-{event.pk}-{request.user.pk}-{timezone.now().strftime('%Y%m%d')}"
        certificate = Certificate.objects.create(
            event=event,
            participant=request.user,
            template=template,
            certificate_number=certificate_number,
            generated_at=timezone.now()
        )
    
    return redirect('certificates:download', pk=certificate.pk)


@login_required
def my_certificates(request):
    """Мои сертификаты"""
    certificates = Certificate.objects.filter(participant=request.user).select_related('event').order_by('-generated_at')
    now = timezone.now()
    return render(request, 'certificates/my_certificates.html', {'certificates': certificates, 'now': now})


@login_required
def event_certificates(request, event_id):
    """Сертификаты мероприятия"""
    event = get_object_or_404(Event, pk=event_id)
    
    if not (request.user == event.organizer or request.user.is_admin):
        messages.error(request, 'Доступ запрещен')
        return redirect('events:home')
    
    certificates = Certificate.objects.filter(event=event).order_by('-generated_at')
    applications = Application.objects.filter(event=event, status='accepted')
    participant_ids_with_certificate = list(certificates.values_list('participant_id', flat=True))
    
    context = {
        'event': event,
        'certificates': certificates,
        'applications': applications,
        'template': CertificateTemplate.objects.filter(event=event).first(),
        'participant_ids_with_certificate': participant_ids_with_certificate,
    }
    
    return render(request, 'certificates/event_certificates.html', context)
