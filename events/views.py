"""
Summary
-------
Вьюхи приложения `events`: главная, список/детали мероприятий, создание/редактирование,
подача и управление заявками, экспорт, онлайн-плеер и настройка динамических полей анкеты.
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.utils import timezone
from django.db.models import Q, Count
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.views.decorators.http import require_http_methods
import csv
import json
import xlsxwriter
from io import BytesIO
from .models import (
    Event, Category, Application, Rating, Review, Building, Room,
    ApplicationRequirement, ApplicationChatMessage
)
from .forms import EventForm, ApplicationForm, ApplicationRequirementForm, get_requirement_formset, DynamicApplicationForm
from certificates.models import CertificateTemplate, Certificate


def faq_view(request):
    return render(request, 'events/faq.html')


class HomeView(ListView):
    model = Event
    template_name = 'events/home.html'
    context_object_name = 'events'
    paginate_by = 6
    
    def get_queryset(self):
        return Event.objects.filter(
            status='published',
            start_date__gt=timezone.now()
        ).order_by('start_date')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['upcoming_events_count'] = self.get_queryset().count()
        
        for event in context['events']:
            if event.max_participants > 0:
                event.progress_percentage = (event.current_participants / event.max_participants) * 100
            else:
                event.progress_percentage = 0
        
        return context


class EventListView(ListView):
    model = Event
    template_name = 'events/list.html'
    context_object_name = 'events'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = Event.objects.filter(status__in=['published', 'ongoing', 'completed'])
        
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(location__icontains=search)
            )
        
        category_id = self.request.GET.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        date_filter = self.request.GET.get('date_filter')
        if date_filter == 'today':
            queryset = queryset.filter(start_date__date=timezone.now().date())
        elif date_filter == 'week':
            queryset = queryset.filter(
                start_date__gte=timezone.now(),
                start_date__lte=timezone.now() + timezone.timedelta(days=7)
            )
        elif date_filter == 'month':
            queryset = queryset.filter(
                start_date__gte=timezone.now(),
                start_date__lte=timezone.now() + timezone.timedelta(days=30)
            )
        queryset = queryset.annotate(
            accepted_count=Count('application', filter=Q(application__status='accepted'))
        )
        return queryset.order_by('start_date')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['search'] = self.request.GET.get('search', '')
        context['selected_category'] = self.request.GET.get('category', '')
        context['date_filter'] = self.request.GET.get('date_filter', '')
        
        events_list = context.get('page_obj')
        if events_list is not None and hasattr(events_list, 'object_list'):
            events_list = events_list.object_list
        else:
            events_list = list(context.get('events', []))
        for event in events_list:
            try:
                mp = event.max_participants or 0
                cp = getattr(event, 'accepted_count', 0) or 0
            except (TypeError, AttributeError):
                mp, cp = 0, 0
            if mp > 0:
                event.progress_percentage = min(100.0, round((cp / mp) * 100, 1))
            else:
                event.progress_percentage = 0
        
        return context


class EventDetailView(DetailView):
    model = Event
    template_name = 'events/detail.html'
    context_object_name = 'event'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        event = self.get_object()
        
        if self.request.user.is_authenticated:
            context['has_applied'] = Application.objects.filter(
                event=event,
                participant=self.request.user
            ).exists()
            
            try:
                context['user_application'] = Application.objects.get(
                    event=event,
                    participant=self.request.user
                )
            except Application.DoesNotExist:
                context['user_application'] = None
        
        context['accepted_count'] = Application.objects.filter(
            event=event,
            status='accepted'
        ).count()
        
        context['event_has_template'] = CertificateTemplate.objects.filter(event=event).exists()
        context['event_ended'] = event.end_date <= timezone.now() if event.end_date else False
        context['user_certificate'] = None
        if self.request.user.is_authenticated and event.has_certificate:
            context['user_certificate'] = Certificate.objects.filter(
                event=event, participant=self.request.user
            ).first()
        context['user_accepted_for_certificate'] = (
            context.get('user_application') and context['user_application'].status == 'accepted'
        )
        
        return context


class EventCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Event
    form_class = EventForm
    template_name = 'events/create.html'
    success_url = reverse_lazy('events:organizer_dashboard')
    
    def test_func(self):
        return self.request.user.is_organizer or self.request.user.is_admin
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        if self.request.method == 'POST':
            kwargs['data'] = self.request.POST
            kwargs['files'] = self.request.FILES
        return kwargs
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['requirement_formset'] = get_requirement_formset(extra=1)(
                self.request.POST, self.request.FILES, prefix='req'
            )
        else:
            context['requirement_formset'] = get_requirement_formset(extra=1)(prefix='req')
        return context
    
    def form_valid(self, form):
        form.instance.organizer = self.request.user
        form.instance.status = 'published'
        self.object = form.save()
        ticket_text = self.request.POST.get('ticket_types_display', '').strip()
        if ticket_text:
            self.object.ticket_types = [s.strip() for s in ticket_text.split('\n') if s.strip()]
        else:
            self.object.ticket_types = ['Участие']
        self.object.save()
        
        requirement_formset = get_requirement_formset(extra=1)(
            self.request.POST, self.request.FILES, prefix='req'
        )
        if requirement_formset.is_valid():
            for f in requirement_formset:
                name = f.cleaned_data.get('name', '').strip()
                if not name:
                    continue
                ApplicationRequirement.objects.create(
                    event=self.object,
                    name=name,
                    requirement_type=f.cleaned_data.get('requirement_type') or 'text',
                    description=f.cleaned_data.get('description', ''),
                    is_required=f.cleaned_data.get('is_required', True),
                    default_value=f.cleaned_data.get('default_value', ''),
                    validation_rules=f.cleaned_data.get('validation_rules') or {},
                    options=f.cleaned_data.get('options') or [],
                    order=f.cleaned_data.get('order') or 0,
                )
            messages.success(self.request, 'Мероприятие и поля заявки созданы!')
        else:
            messages.success(
                self.request,
                'Мероприятие создано! Поля заявки можно добавить при редактировании.'
            )
        return redirect(self.success_url)


class EventUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Event
    form_class = EventForm
    template_name = 'events/edit.html'
    context_object_name = 'event'

    def test_func(self):
        event = self.get_object()
        return (self.request.user == event.organizer or 
                self.request.user.is_admin)

    def get_success_url(self):
        return reverse_lazy('events:detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.object:
            context['initial_start_date'] = self.object.start_date.strftime('%Y-%m-%dT%H:%M') if self.object.start_date else ''
            context['initial_end_date'] = self.object.end_date.strftime('%Y-%m-%dT%H:%M') if self.object.end_date else ''
            context['ticket_types_initial'] = '\n'.join(self.object.ticket_types) if self.object.ticket_types else 'Участие'
            reqs = list(self.object.application_requirements.all().order_by('order', 'id'))
            extra_edit = max(1, 3 - len(reqs))
            initial_reqs = [
                {
                    'name': r.name, 'requirement_type': r.requirement_type, 'description': r.description or '',
                    'is_required': r.is_required, 'default_value': r.default_value or '',
                    'validation_rules': json.dumps(r.validation_rules, ensure_ascii=False) if r.validation_rules else '',
                    'options': '\n'.join(r.options) if r.options else '', 'order': r.order,
                }
                for r in reqs
            ]
        else:
            initial_reqs = []
        if self.request.POST:
            context['requirement_formset'] = get_requirement_formset(extra=extra_edit)(self.request.POST, prefix='req', initial=initial_reqs)
        else:
            context['requirement_formset'] = get_requirement_formset(extra=extra_edit)(prefix='req', initial=initial_reqs)
        return context
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        if self.request.method == 'POST':
            kwargs['files'] = self.request.FILES
            if self.object and kwargs.get('data'):
                data = kwargs['data'].copy()
                if not data.get('start_date') and self.object.start_date:
                    data['start_date'] = self.object.start_date.strftime('%Y-%m-%dT%H:%M')
                if not data.get('end_date') and self.object.end_date:
                    data['end_date'] = self.object.end_date.strftime('%Y-%m-%dT%H:%M')
                kwargs['data'] = data
        return kwargs
    
    def form_valid(self, form):
        context = self.get_context_data(form=form)
        requirement_formset = context['requirement_formset']
        
        if requirement_formset.is_valid():
            self.object = form.save()
            ticket_text = self.request.POST.get('ticket_types_display', '').strip()
            if ticket_text:
                self.object.ticket_types = [s.strip() for s in ticket_text.split('\n') if s.strip()]
            if not getattr(self.object, 'ticket_types', None):
                self.object.ticket_types = ['Участие']
            self.object.save()
            
            self.object.application_requirements.all().delete()
            for f in requirement_formset:
                name = f.cleaned_data.get('name', '').strip()
                if not name:
                    continue
                ApplicationRequirement.objects.create(
                    event=self.object,
                    name=name,
                    requirement_type=f.cleaned_data.get('requirement_type') or 'text',
                    description=f.cleaned_data.get('description', ''),
                    is_required=f.cleaned_data.get('is_required', True),
                    default_value=f.cleaned_data.get('default_value', ''),
                    validation_rules=f.cleaned_data.get('validation_rules') or {},
                    options=f.cleaned_data.get('options') or [],
                    order=f.cleaned_data.get('order') or 0,
                )
            messages.success(self.request, 'Мероприятие и поля заявки обновлены!')
            return redirect(self.get_success_url())
        messages.error(self.request, 'Исправьте ошибки в полях заявки.')
        return self.render_to_response(self.get_context_data(form=form))


class EventDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Event
    template_name = 'events/delete.html'
    success_url = reverse_lazy('events:organizer_dashboard')
    
    def test_func(self):
        event = self.get_object()
        return (self.request.user == event.organizer or 
                self.request.user.is_admin)
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Мероприятие успешно удалено!')
        return super().delete(request, *args, **kwargs)


@login_required
def create_application(request, pk):
    event = get_object_or_404(Event, pk=pk)
    
    if not event.can_register:
        messages.error(request, 'Регистрация на это мероприятие закрыта!')
        return redirect('events:detail', pk=pk)
    
    if Application.objects.filter(event=event, participant=request.user).exists():
        messages.warning(request, 'Вы уже подали заявку на это мероприятие!')
        return redirect('events:detail', pk=pk)
    
    has_requirements = event.application_requirements.filter(is_active=True).exists()
    ticket_types = event.get_ticket_types_display()
    
    if request.method == 'POST':
        ticket_type = request.POST.get('ticket_type', '').strip()
        if ticket_types and not ticket_type and has_requirements:
            ticket_type = ticket_types[0] if ticket_types else ''
        
        if has_requirements:
            dynamic_form = DynamicApplicationForm(event, request.POST, request.FILES)
            app_form = ApplicationForm(request.POST)
            if dynamic_form.is_valid() and app_form.is_valid():
                application = Application(
                    event=event, participant=request.user,
                    comment=app_form.cleaned_data.get('comment', ''),
                    ticket_type=ticket_type
                )
                application.save()
                dynamic_form.save_application_data(application)
                messages.success(request, 'Заявка успешно подана!')
                return redirect('events:detail', pk=pk)
            form = app_form
            form.dynamic_form = dynamic_form
        else:
            form = ApplicationForm(request.POST)
            if form.is_valid():
                application = form.save(commit=False)
                application.event = event
                application.participant = request.user
                application.ticket_type = ticket_type or (ticket_types[0] if ticket_types else '')
                application.save()
                messages.success(request, 'Заявка успешно подана!')
                return redirect('events:detail', pk=pk)
    else:
        form = ApplicationForm()
        if has_requirements:
            form.dynamic_form = DynamicApplicationForm(event)
        else:
            form.dynamic_form = None
    
    return render(request, 'events/application.html', {
        'form': form,
        'event': event,
        'ticket_types': ticket_types,
        'has_requirements': has_requirements,
    })


@login_required
def organizer_dashboard(request):
    if not (request.user.is_organizer or request.user.is_admin):
        messages.error(request, 'У вас нет доступа к этой странице!')
        return redirect('events:home')
    
    events = Event.objects.filter(organizer=request.user)
    
    total_events = events.count()
    published_events = events.filter(status='published').count()
    ongoing_events = events.filter(status='ongoing').count()
    completed_events = events.filter(status='completed').count()
    
    recent_applications = Application.objects.filter(
        event__organizer=request.user
    ).order_by('-created_at')[:10]
    
    context = {
        'events': events.order_by('-created_at')[:5],
        'total_events': total_events,
        'published_events': published_events,
        'ongoing_events': ongoing_events,
        'completed_events': completed_events,
        'recent_applications': recent_applications,
    }
    
    return render(request, 'events/organizer_dashboard.html', context)


@login_required
def manage_applications(request, pk):
    event = get_object_or_404(Event, pk=pk)

    if not (request.user == event.organizer or request.user.is_admin):
        messages.error(request, 'У вас нет доступа к этой странице!')
        return redirect('events:home')
    
    applications = Application.objects.filter(event=event).order_by('-created_at')
    
    accepted_applications = applications.filter(status='accepted').count()
    rejected_applications = applications.filter(status='rejected').count()
    pending_applications = applications.filter(status='pending').count()
    
    if request.method == 'POST':
        application_id = request.POST.get('application_id')
        action = request.POST.get('action')
        
        if application_id and action:
            application = get_object_or_404(Application, pk=application_id)
            
            if action == 'accept':
                new_accepted_count = accepted_applications + (1 if application.status != 'accepted' else 0)
                if event.max_participants is not None and new_accepted_count > event.max_participants:
                    messages.error(
                        request,
                        f'Нельзя принять заявку: мест на мероприятии не больше {event.max_participants} (сейчас принято {accepted_applications}).'
                    )
                else:
                    application.status = 'accepted'
                    application.save()
                    event.current_participants = Application.objects.filter(
                        event=event, status='accepted'
                    ).count()
                    event.save(update_fields=['current_participants'])
                    messages.success(request, f'Заявка от {application.participant.username} принята!')
            elif action == 'reject':
                application.status = 'rejected'
                application.save()
                event.current_participants = Application.objects.filter(
                    event=event, status='accepted'
                ).count()
                event.save(update_fields=['current_participants'])
                messages.info(request, f'Заявка от {application.participant.username} отклонена!')
    
    context = {
        'event': event,
        'applications': applications,
        'accepted_applications': accepted_applications,
        'rejected_applications': rejected_applications,
        'pending_applications': pending_applications,
    }
    
    return render(request, 'events/manage_applications.html', context)


@login_required
def my_applications(request):
    applications = Application.objects.filter(
        participant=request.user
    ).order_by('-created_at')
    
    return render(request, 'events/my_applications.html', {
        'applications': applications,
    })


@login_required
def application_chat(request, application_id):
    """Чат по заявке между организатором события и участником."""
    application = get_object_or_404(Application, pk=application_id)
    event = application.event
    is_organizer = request.user == event.organizer or request.user.is_admin
    is_participant = request.user == application.participant

    if not (is_organizer or is_participant):
        messages.error(request, 'У вас нет доступа к этому чату.')
        return redirect('events:home')

    if application.status == 'pending':
        messages.info(request, 'Чат станет доступен после решения по заявке.')
        return redirect('events:detail', pk=event.pk)

    if request.method == 'POST':
        text = (request.POST.get('message') or '').strip()
        if text:
            ApplicationChatMessage.objects.create(
                application=application,
                sender=request.user,
                message=text
            )
            return redirect('events:application_chat', application_id=application.pk)
        messages.warning(request, 'Сообщение не должно быть пустым.')

    messages_qs = application.chat_messages.select_related('sender')
    other_party = event.organizer if is_participant else application.participant
    messages_qs.exclude(sender=request.user).filter(is_read=False).update(is_read=True)

    return render(request, 'events/application_chat.html', {
        'application': application,
        'event': event,
        'chat_messages': messages_qs,
        'other_party': other_party,
    })


@login_required
def export_events_csv(request):
    """Экспорт мероприятий в CSV"""
    if not (request.user.is_organizer or request.user.is_admin):
        messages.error(request, 'Доступ запрещен')
        return redirect('events:home')
    
    events = Event.objects.all()
    if request.user.is_organizer and not request.user.is_admin:
        events = events.filter(organizer=request.user)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="events.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Название', 'Описание', 'Категория', 'Организатор', 
        'Дата начала', 'Дата окончания', 'Место', 
        'Макс. участников', 'Текущие участники', 'Статус'
    ])
    
    for event in events:
        writer.writerow([
            event.title,
            event.description,
            event.category.name if event.category else '',
            event.organizer.get_full_name() or event.organizer.username,
            event.start_date.strftime('%d.%m.%Y %H:%M'),
            event.end_date.strftime('%d.%m.%Y %H:%M'),
            event.location,
            event.max_participants,
            event.current_participants,
            event.get_status_display()
        ])
    
    return response


@login_required
def export_events_excel(request):
    """Экспорт мероприятий в Excel"""
    if not (request.user.is_organizer or request.user.is_admin):
        messages.error(request, 'Доступ запрещен')
        return redirect('events:home')
    
    events = Event.objects.all()
    if request.user.is_organizer and not request.user.is_admin:
        events = events.filter(organizer=request.user)
    
    output = BytesIO()
    workbook = xlsxwriter.Workbook(output)
    worksheet = workbook.add_worksheet('Мероприятия')
    
    header_format = workbook.add_format({
        'bold': True,
        'bg_color': '#4a9eff',
        'font_color': 'white',
        'border': 1
    })
    
    cell_format = workbook.add_format({
        'border': 1,
        'text_wrap': True
    })
    
    headers = [
        'Название', 'Описание', 'Категория', 'Организатор', 
        'Дата начала', 'Дата окончания', 'Место', 
        'Макс. участников', 'Текущие участники', 'Статус'
    ]
    
    for col, header in enumerate(headers):
        worksheet.write(0, col, header, header_format)
        worksheet.set_column(col, col, 20)
    
    for row, event in enumerate(events, start=1):
        worksheet.write(row, 0, event.title, cell_format)
        worksheet.write(row, 1, event.description[:100] + '...' if len(event.description) > 100 else event.description, cell_format)
        worksheet.write(row, 2, event.category.name if event.category else '', cell_format)
        worksheet.write(row, 3, event.organizer.get_full_name() or event.organizer.username, cell_format)
        worksheet.write(row, 4, event.start_date.strftime('%d.%m.%Y %H:%M'), cell_format)
        worksheet.write(row, 5, event.end_date.strftime('%d.%m.%Y %H:%M'), cell_format)
        worksheet.write(row, 6, event.location, cell_format)
        worksheet.write(row, 7, event.max_participants, cell_format)
        worksheet.write(row, 8, event.current_participants, cell_format)
        worksheet.write(row, 9, event.get_status_display(), cell_format)
    
    workbook.close()
    output.seek(0)
    
    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="events.xlsx"'
    
    return response


@login_required
def export_applications_csv(request, event_id):
    """Экспорт заявок мероприятия в CSV"""
    event = get_object_or_404(Event, pk=event_id)
    
    if not (request.user == event.organizer or request.user.is_admin):
        messages.error(request, 'Доступ запрещен')
        return redirect('events:home')
    
    applications = Application.objects.filter(event=event)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="applications_{event.title}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Участник', 'Email', 'Телефон', 'Статус', 
        'Дата подачи', 'Комментарий'
    ])
    
    for app in applications:
        writer.writerow([
            app.participant.get_full_name() or app.participant.username,
            app.participant.email,
            app.participant.phone or '',
            app.get_status_display(),
            app.created_at.strftime('%d.%m.%Y %H:%M'),
            app.comment or ''
        ])
    
    return response


@login_required
def export_certificates_csv(request, event_id):
    """Экспорт сертификатов мероприятия в CSV"""
    event = get_object_or_404(Event, pk=event_id)
    
    if not (request.user == event.organizer or request.user.is_admin):
        messages.error(request, 'Доступ запрещен')
        return redirect('events:home')
    
    from certificates.models import Certificate
    certificates = Certificate.objects.filter(event=event)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="certificates_{event.title}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Номер сертификата', 'Участник', 'Email', 
        'Дата генерации', 'Название мероприятия'
    ])
    
    for cert in certificates:
        writer.writerow([
            cert.certificate_number,
            cert.participant.get_full_name() or cert.participant.username,
            cert.participant.email,
            cert.generated_at.strftime('%d.%m.%Y %H:%M'),
            cert.event.title
        ])
    
    return response


@require_http_methods(["GET"])
def get_rooms_by_building(request):
    """Получить комнаты по зданию для каскадного выбора"""
    building_id = request.GET.get('building_id')
    
    if not building_id:
        return JsonResponse({'rooms': []})
    
    try:
        building = Building.objects.get(id=building_id, is_active=True)
        rooms = building.rooms.filter(is_active=True).order_by('name')
        
        rooms_data = []
        for room in rooms:
            rooms_data.append({
                'id': room.id,
                'name': room.name,
                'full_name': room.full_name,
                'capacity': room.capacity,
                'floor': room.floor,
                'has_projector': room.has_projector,
                'has_wifi': room.has_wifi,
                'has_computers': room.has_computers
            })
        
        return JsonResponse({'rooms': rooms_data})
        
    except Building.DoesNotExist:
        return JsonResponse({'rooms': []})


@require_http_methods(["GET"])
def check_room_availability(request):
    """Проверить доступность комнаты"""
    room_id = request.GET.get('room_id')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    event_id = request.GET.get('event_id')
    
    if not all([room_id, start_date, end_date]):
        return JsonResponse({'available': False, 'message': 'Не все параметры указаны'})
    
    try:
        from datetime import datetime
        start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        room = Room.objects.get(id=room_id)
        
        event = None
        if event_id:
            event = Event.objects.get(id=event_id)
        
        is_available = room.is_available(start_dt, end_dt, exclude_event=event)
        
        if is_available:
            return JsonResponse({
                'available': True, 
                'message': f'Комната {room.full_name} доступна в указанное время'
            })
        else:
            return JsonResponse({
                'available': False, 
                'message': f'Комната {room.full_name} занята в указанное время'
            })
            
    except (Room.DoesNotExist, Event.DoesNotExist, ValueError) as e:
        return JsonResponse({'available': False, 'message': 'Ошибка проверки доступности'})


@login_required
def online_player(request, event_id):
    """Онлайн плеер для мероприятия"""
    event = get_object_or_404(Event, pk=event_id)
    
    if event.format not in ['online', 'hybrid']:
        messages.error(request, 'Это мероприятие не имеет онлайн трансляции')
        return redirect('events:detail', pk=event_id)
    
    if not (request.user == event.organizer or 
            request.user.is_admin or
            event.application_set.filter(participant=request.user, status='accepted').exists()):
        messages.error(request, 'Доступ к трансляции только для участников')
        return redirect('events:detail', pk=event_id)
    
    return render(request, 'events/online_player.html', {'event': event})


@login_required
def manage_application_requirements(request, event_id):
    """Управление требованиями к заявкам мероприятия"""
    event = get_object_or_404(Event, pk=event_id)
    
    if not (request.user == event.organizer or request.user.is_admin):
        messages.error(request, 'Доступ запрещен')
        return redirect('events:detail', pk=event_id)
    
    if request.method == 'POST':
        form = ApplicationRequirementForm(request.POST)
        if form.is_valid():
            requirement = form.save(commit=False)
            requirement.event = event
            requirement.save()
            messages.success(request, 'Требование успешно добавлено')
            return redirect('events:manage_requirements', event_id=event_id)
    else:
        form = ApplicationRequirementForm()
    
    requirements = ApplicationRequirement.objects.filter(event=event).order_by('order', 'id')
    
    return render(request, 'events/manage_requirements.html', {
        'event': event,
        'form': form,
        'requirements': requirements
    })


@login_required
def edit_application_requirement(request, event_id, requirement_id):
    """Редактирование требования к заявке"""
    event = get_object_or_404(Event, pk=event_id)
    requirement = get_object_or_404(ApplicationRequirement, pk=requirement_id, event=event)
    
    if not (request.user == event.organizer or request.user.is_admin):
        messages.error(request, 'Доступ запрещен')
        return redirect('events:detail', pk=event_id)
    
    if request.method == 'POST':
        form = ApplicationRequirementForm(request.POST, instance=requirement)
        if form.is_valid():
            form.save()
            messages.success(request, 'Требование успешно обновлено')
            return redirect('events:manage_requirements', event_id=event_id)
    else:
        form = ApplicationRequirementForm(instance=requirement)
        if requirement.options:
            form.initial['options'] = '\n'.join(requirement.options)
        if requirement.validation_rules:
            import json
            form.initial['validation_rules'] = json.dumps(requirement.validation_rules, ensure_ascii=False)
    
    return render(request, 'events/edit_requirement.html', {
        'event': event,
        'requirement': requirement,
        'form': form
    })


@login_required
def delete_application_requirement(request, event_id, requirement_id):
    """Удаление требования к заявке"""
    event = get_object_or_404(Event, pk=event_id)
    requirement = get_object_or_404(ApplicationRequirement, pk=requirement_id, event=event)
    
    if not (request.user == event.organizer or request.user.is_admin):
        messages.error(request, 'Доступ запрещен')
        return redirect('events:detail', pk=event_id)
    
    if request.method == 'POST':
        requirement_name = requirement.name
        requirement.delete()
        messages.success(request, f'Требование "{requirement_name}" успешно удалено')
        return redirect('events:manage_requirements', event_id=event_id)
    
    return render(request, 'events/delete_requirement.html', {
        'event': event,
        'requirement': requirement
    })
