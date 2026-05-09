from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db.models import Q
from django.contrib import messages
from datetime import datetime, timedelta
import json
from .models import Calendar, CalendarEvent, EventSchedule, EventAttendance, CalendarShare
from events.models import Event
from .forms import CalendarForm, EventScheduleForm


@login_required
def calendar_view(request):
    """Основной вид календаря"""
    calendars = Calendar.objects.filter(
        Q(owner=request.user) | Q(shares__shared_with=request.user)
    ).distinct()
    
    start_date = request.GET.get('start')
    end_date = request.GET.get('end')
    
    events = []
    if start_date and end_date:
        start = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        end = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        calendar_events = CalendarEvent.objects.filter(
            calendar__in=calendars,
            start_time__gte=start,
            end_time__lte=end
        ).select_related('event', 'calendar')
        
        for cal_event in calendar_events:
            events.append({
                'id': cal_event.id,
                'title': cal_event.event.title,
                'start': cal_event.start_time.isoformat(),
                'end': cal_event.end_time.isoformat(),
                'color': cal_event.calendar.color,
                'url': f"/events/{cal_event.event.pk}/",
                'extendedProps': {
                    'calendar': cal_event.calendar.name,
                    'event_id': cal_event.event.pk,
                    'calendar_event_id': cal_event.id
                }
            })
    
    context = {
        'calendars': calendars,
        'events_json': json.dumps(events),
    }
    
    return render(request, 'calendar/calendar.html', context)


@login_required
def create_calendar(request):
    if request.method == 'POST':
        form = CalendarForm(request.POST)
        if form.is_valid():
            calendar = form.save(commit=False)
            calendar.owner = request.user
            calendar.save()
            return JsonResponse({'success': True, 'id': calendar.id})
        return JsonResponse({'success': False, 'errors': form.errors})
    
    form = CalendarForm()
    return render(request, 'calendar/create_calendar.html', {'form': form})


@login_required
def edit_calendar(request, pk):
    calendar = get_object_or_404(Calendar, pk=pk, owner=request.user)
    
    if request.method == 'POST':
        form = CalendarForm(request.POST, instance=calendar)
        if form.is_valid():
            form.save()
            return JsonResponse({'success': True})
        return JsonResponse({'success': False, 'errors': form.errors})
    
    form = CalendarForm(instance=calendar)
    return render(request, 'calendar/edit_calendar.html', {'form': form, 'calendar': calendar})


@login_required
def delete_calendar(request, pk):
    calendar = get_object_or_404(Calendar, pk=pk, owner=request.user)
    
    if request.method == 'POST':
        calendar.delete()
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False, 'error': 'Method not allowed'})


@login_required
def add_event_to_calendar(request, event_id, calendar_id):
    event = get_object_or_404(Event, pk=event_id)
    calendar = get_object_or_404(Calendar, pk=calendar_id)
    
    if calendar.owner != request.user and not calendar.shares.filter(shared_with=request.user).exists():
        return JsonResponse({'success': False, 'error': 'Доступ запрещен'})
    
    if CalendarEvent.objects.filter(calendar=calendar, event=event).exists():
        return JsonResponse({'success': False, 'error': 'Мероприятие уже добавлено'})
    
    calendar_event = CalendarEvent.objects.create(
        calendar=calendar,
        event=event,
        start_time=event.start_date,
        end_time=event.end_date
    )
    
    return JsonResponse({'success': True, 'id': calendar_event.id})


@login_required
def remove_event_from_calendar(request, event_id, calendar_id):
    event = get_object_or_404(Event, pk=event_id)
    calendar = get_object_or_404(Calendar, pk=calendar_id)
    
    if calendar.owner != request.user and not calendar.shares.filter(shared_with=request.user, permission__in=['write', 'admin']).exists():
        return JsonResponse({'success': False, 'error': 'Доступ запрещен'})
    
    calendar_event = CalendarEvent.objects.filter(calendar=calendar, event=event).first()
    if calendar_event:
        calendar_event.delete()
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False, 'error': 'Мероприятие не найдено'})


@login_required
def event_schedule(request, event_id):
    event = get_object_or_404(Event, pk=event_id)
    
    if not (request.user == event.organizer or request.user.is_admin):
        messages.error(request, 'Доступ запрещен')
        return redirect('events:detail', pk=event.pk)
    
    schedules = EventSchedule.objects.filter(event=event).order_by('start_time')
    
    context = {
        'event': event,
        'schedules': schedules,
    }
    
    return render(request, 'calendar/event_schedule.html', context)


@login_required
def create_schedule(request, event_id):
    event = get_object_or_404(Event, pk=event_id)
    
    if not (request.user == event.organizer or request.user.is_admin):
        return JsonResponse({'success': False, 'error': 'Доступ запрещен'})
    
    if request.method == 'POST':
        form = EventScheduleForm(request.POST)
        if form.is_valid():
            schedule = form.save(commit=False)
            schedule.event = event
            schedule.save()
            return JsonResponse({'success': True, 'id': schedule.id})
        return JsonResponse({'success': False, 'errors': form.errors})
    
    form = EventScheduleForm()
    return render(request, 'calendar/create_schedule.html', {'form': form, 'event': event})


@login_required
def edit_schedule(request, pk):
    schedule = get_object_or_404(EventSchedule, pk=pk)
    
    if not (request.user == schedule.event.organizer or request.user.is_admin):
        return JsonResponse({'success': False, 'error': 'Доступ запрещен'})
    
    if request.method == 'POST':
        form = EventScheduleForm(request.POST, instance=schedule)
        if form.is_valid():
            form.save()
            return JsonResponse({'success': True})
        return JsonResponse({'success': False, 'errors': form.errors})
    
    form = EventScheduleForm(instance=schedule)
    return render(request, 'calendar/edit_schedule.html', {'form': form, 'schedule': schedule})


@login_required
def delete_schedule(request, pk):
    schedule = get_object_or_404(EventSchedule, pk=pk)
    
    if not (request.user == schedule.event.organizer or request.user.is_admin):
        return JsonResponse({'success': False, 'error': 'Доступ запрещен'})
    
    if request.method == 'POST':
        schedule.delete()
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False, 'error': 'Method not allowed'})


@login_required
def manage_attendance(request, schedule_id):
    schedule = get_object_or_404(EventSchedule, pk=schedule_id)
    
    if not (request.user == schedule.event.organizer or request.user.is_admin):
        messages.error(request, 'Доступ запрещен')
        return redirect('events:detail', pk=schedule.event.pk)
    
    attendances = EventAttendance.objects.filter(schedule=schedule).select_related('participant')
    
    context = {
        'schedule': schedule,
        'attendances': attendances,
    }
    
    return render(request, 'calendar/manage_attendance.html', context)


@login_required
def check_in_attendance(request, attendance_id):
    attendance = get_object_or_404(EventAttendance, pk=attendance_id)
    
    if not (request.user == attendance.schedule.event.organizer or request.user.is_admin):
        return JsonResponse({'success': False, 'error': 'Доступ запрещен'})
    
    if not attendance.attended:
        attendance.attended = True
        attendance.check_in_time = timezone.now()
        attendance.save()
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False, 'error': 'Участник уже зарегистрирован'})


@login_required
def check_out_attendance(request, attendance_id):
    attendance = get_object_or_404(EventAttendance, pk=attendance_id)
    
    if not (request.user == attendance.schedule.event.organizer or request.user.is_admin):
        return JsonResponse({'success': False, 'error': 'Доступ запрещен'})
    
    if attendance.attended and not attendance.check_out_time:
        attendance.check_out_time = timezone.now()
        attendance.save()
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False, 'error': 'Невозможно зарегистрировать выход'})


@login_required
def share_calendar(request, pk):
    calendar = get_object_or_404(Calendar, pk=pk, owner=request.user)
    
    if request.method == 'POST':
        email = request.POST.get('email')
        permission = request.POST.get('permission', 'read')
        
        try:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            shared_with = User.objects.get(email=email)
            
            share, created = CalendarShare.objects.get_or_create(
                calendar=calendar,
                shared_with=shared_with,
                defaults={'permission': permission}
            )
            
            if not created:
                share.permission = permission
                share.save()
            
            return JsonResponse({'success': True})
        except User.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Пользователь не найден'})
    
    shares = CalendarShare.objects.filter(calendar=calendar).select_related('shared_with')
    return render(request, 'calendar/share_calendar.html', {'calendar': calendar, 'shares': shares})


@login_required
def calendar_list_api(request):
    calendars = Calendar.objects.filter(
        Q(owner=request.user) | Q(shares__shared_with=request.user)
    ).distinct().values('id', 'name', 'color', 'owner__username', 'is_default')
    
    return JsonResponse({'calendars': list(calendars)})


@login_required
def upcoming_events(request):
    calendars = Calendar.objects.filter(
        Q(owner=request.user) | Q(shares__shared_with=request.user)
    ).distinct()
    
    now = timezone.now()
    upcoming = CalendarEvent.objects.filter(
        calendar__in=calendars,
        start_time__gte=now,
        start_time__lte=now + timedelta(days=7)
    ).select_related('event', 'calendar').order_by('start_time')[:10]
    
    return render(request, 'calendar/upcoming_events.html', {'upcoming': upcoming})
