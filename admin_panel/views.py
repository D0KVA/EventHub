"""
Summary
-------
Админ-панель проекта (кастомная): CRUD для основных сущностей, аудит действий (AdminLog),
и экспорт резервной копии данных. Доступ ограничен ролью администратора.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, TemplateView
from django.urls import reverse_lazy
from django.http import HttpResponse
from django.utils import timezone
from django.db import connection
import json
import os

from .mixins import AdminRequiredMixin
from .models import AdminLog


def _admin_required(view_func):
    """Декоратор: только админ."""
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated or not getattr(request.user, 'is_admin', False):
            messages.error(request, 'Доступ только для администратора.')
            return redirect('events:home')
        return view_func(request, *args, **kwargs)
    return wrapped


def _log_action(request, action, model_name='', object_repr='', message=''):
    """Записать действие в AdminLog."""
    try:
        AdminLog.objects.create(
            user=request.user,
            action=action,
            model_name=model_name,
            object_repr=object_repr[:255] if object_repr else '',
            message=message[:1000] if message else '',
        )
    except Exception:
        pass


class AdminDashboardView(AdminRequiredMixin, TemplateView):
    """Главная страница панели администратора."""
    template_name = 'admin_panel/dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['tables'] = [
            {'name': 'Пользователи', 'url_name': 'admin_panel:user_list', 'icon': 'bi-people'},
            {'name': 'Категории', 'url_name': 'admin_panel:category_list', 'icon': 'bi-tag'},
            {'name': 'Здания', 'url_name': 'admin_panel:building_list', 'icon': 'bi-building'},
            {'name': 'Аудитории', 'url_name': 'admin_panel:room_list', 'icon': 'bi-door-open'},
            {'name': 'Мероприятия', 'url_name': 'admin_panel:event_list', 'icon': 'bi-calendar-event'},
            {'name': 'Заявки', 'url_name': 'admin_panel:application_list', 'icon': 'bi-clipboard-check'},
            {'name': 'Шаблоны сертификатов', 'url_name': 'admin_panel:certtemplate_list', 'icon': 'bi-award'},
            {'name': 'Сертификаты', 'url_name': 'admin_panel:certificate_list', 'icon': 'bi-file-earmark-pdf'},
        ]
        return ctx


from users.models import User
from .forms import AdminUserCreateForm

def _list_context(ctx, model_verbose_name_plural, create_url, update_url, delete_url, fields):
    ctx['model_verbose_name_plural'] = model_verbose_name_plural
    ctx['create_url'] = create_url
    ctx['update_url'] = update_url
    ctx['delete_url'] = delete_url
    ctx['fields'] = fields
    rows = []
    for obj in ctx.get('object_list', []):
        vals = []
        for f in fields:
            v = getattr(obj, f, None)
            if v is None:
                vals.append('—')
            elif callable(getattr(v, 'strftime', None)):
                vals.append(v.strftime('%d.%m.%Y %H:%M'))
            else:
                vals.append(str(v)[:50])
        rows.append((obj, vals))
    ctx['rows'] = rows
    return ctx


class UserList(AdminRequiredMixin, ListView):
    model = User
    template_name = 'admin_panel/list.html'
    context_object_name = 'object_list'
    paginate_by = 20

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        return _list_context(ctx, 'Пользователи', 'admin_panel:user_create', 'admin_panel:user_update', 'admin_panel:user_delete', ['username', 'email', 'role', 'date_joined'])


class UserCreate(AdminRequiredMixin, CreateView):
    model = User
    template_name = 'admin_panel/form.html'
    form_class = AdminUserCreateForm
    success_url = reverse_lazy('admin_panel:user_list')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = 'Пользователь'
        ctx['list_url'] = 'admin_panel:user_list'
        return ctx

    def form_valid(self, form):
        r = super().form_valid(form)
        _log_action(self.request, 'create', 'User', str(self.object), '')
        messages.success(self.request, 'Пользователь создан.')
        return r


class UserUpdate(AdminRequiredMixin, UpdateView):
    model = User
    template_name = 'admin_panel/form.html'
    fields = ['username', 'email', 'first_name', 'last_name', 'role', 'phone', 'is_active']
    success_url = reverse_lazy('admin_panel:user_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = 'Пользователь'
        ctx['list_url'] = 'admin_panel:user_list'
        return ctx

    def form_valid(self, form):
        r = super().form_valid(form)
        _log_action(self.request, 'update', 'User', str(self.object), '')
        messages.success(self.request, 'Пользователь сохранён.')
        return r


class UserDelete(AdminRequiredMixin, DeleteView):
    model = User
    template_name = 'admin_panel/confirm_delete.html'
    success_url = reverse_lazy('admin_panel:user_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = 'Пользователь'
        ctx['list_url'] = 'admin_panel:user_list'
        return ctx

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        _log_action(request, 'delete', 'User', str(obj), '')
        messages.success(request, 'Пользователь удалён.')
        return super().delete(request, *args, **kwargs)


from events.models import Category

class CategoryList(AdminRequiredMixin, ListView):
    model = Category
    template_name = 'admin_panel/list.html'
    context_object_name = 'object_list'
    paginate_by = 20

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        return _list_context(ctx, Category._meta.verbose_name_plural, 'admin_panel:category_create', 'admin_panel:category_update', 'admin_panel:category_delete', ['name', 'description'])


class CategoryCreate(AdminRequiredMixin, CreateView):
    model = Category
    template_name = 'admin_panel/form.html'
    fields = ['name', 'description']
    success_url = reverse_lazy('admin_panel:category_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Category._meta.verbose_name
        ctx['list_url'] = 'admin_panel:category_list'
        return ctx

    def form_valid(self, form):
        r = super().form_valid(form)
        _log_action(self.request, 'create', 'Category', str(self.object), '')
        messages.success(self.request, 'Категория создана.')
        return r


class CategoryUpdate(AdminRequiredMixin, UpdateView):
    model = Category
    template_name = 'admin_panel/form.html'
    fields = ['name', 'description']
    success_url = reverse_lazy('admin_panel:category_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Category._meta.verbose_name
        ctx['list_url'] = 'admin_panel:category_list'
        return ctx

    def form_valid(self, form):
        r = super().form_valid(form)
        _log_action(self.request, 'update', 'Category', str(self.object), '')
        messages.success(self.request, 'Категория сохранена.')
        return r


class CategoryDelete(AdminRequiredMixin, DeleteView):
    model = Category
    template_name = 'admin_panel/confirm_delete.html'
    success_url = reverse_lazy('admin_panel:category_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Category._meta.verbose_name
        ctx['list_url'] = 'admin_panel:category_list'
        return ctx

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        _log_action(request, 'delete', 'Category', str(obj), '')
        messages.success(request, 'Категория удалена.')
        return super().delete(request, *args, **kwargs)


from events.models import Building, Room, Event, Application
from certificates.models import CertificateTemplate, Certificate

class BuildingList(AdminRequiredMixin, ListView):
    model = Building
    template_name = 'admin_panel/list.html'
    context_object_name = 'object_list'
    paginate_by = 20

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        return _list_context(ctx, Building._meta.verbose_name_plural, 'admin_panel:building_create', 'admin_panel:building_update', 'admin_panel:building_delete', ['name', 'address', 'is_active'])


class BuildingCreate(AdminRequiredMixin, CreateView):
    model = Building
    template_name = 'admin_panel/form.html'
    fields = ['name', 'description', 'address', 'image', 'is_active']
    success_url = reverse_lazy('admin_panel:building_list')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Building._meta.verbose_name
        ctx['list_url'] = 'admin_panel:building_list'
        return ctx

    def form_valid(self, form):
        r = super().form_valid(form)
        _log_action(self.request, 'create', 'Building', str(self.object), '')
        messages.success(self.request, 'Здание создано.')
        return r


class BuildingUpdate(AdminRequiredMixin, UpdateView):
    model = Building
    template_name = 'admin_panel/form.html'
    fields = ['name', 'description', 'address', 'image', 'is_active']
    success_url = reverse_lazy('admin_panel:building_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Building._meta.verbose_name
        ctx['list_url'] = 'admin_panel:building_list'
        return ctx

    def form_valid(self, form):
        r = super().form_valid(form)
        _log_action(self.request, 'update', 'Building', str(self.object), '')
        messages.success(self.request, 'Здание сохранено.')
        return r


class BuildingDelete(AdminRequiredMixin, DeleteView):
    model = Building
    template_name = 'admin_panel/confirm_delete.html'
    success_url = reverse_lazy('admin_panel:building_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Building._meta.verbose_name
        ctx['list_url'] = 'admin_panel:building_list'
        return ctx

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        _log_action(request, 'delete', 'Building', str(obj), '')
        messages.success(request, 'Здание удалено.')
        return super().delete(request, *args, **kwargs)


class RoomList(AdminRequiredMixin, ListView):
    model = Room
    template_name = 'admin_panel/list.html'
    context_object_name = 'object_list'
    paginate_by = 20

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        return _list_context(ctx, Room._meta.verbose_name_plural, 'admin_panel:room_create', 'admin_panel:room_update', 'admin_panel:room_delete', ['building', 'name', 'capacity', 'is_active'])


class RoomCreate(AdminRequiredMixin, CreateView):
    model = Room
    template_name = 'admin_panel/form.html'
    fields = ['building', 'name', 'description', 'capacity', 'floor', 'image', 'has_projector', 'has_wifi', 'has_computers', 'is_active']
    success_url = reverse_lazy('admin_panel:room_list')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Room._meta.verbose_name
        ctx['list_url'] = 'admin_panel:room_list'
        return ctx

    def form_valid(self, form):
        r = super().form_valid(form)
        _log_action(self.request, 'create', 'Room', str(self.object), '')
        messages.success(self.request, 'Аудитория создана.')
        return r


class RoomUpdate(AdminRequiredMixin, UpdateView):
    model = Room
    template_name = 'admin_panel/form.html'
    fields = ['building', 'name', 'description', 'capacity', 'floor', 'image', 'has_projector', 'has_wifi', 'has_computers', 'is_active']
    success_url = reverse_lazy('admin_panel:room_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Room._meta.verbose_name
        ctx['list_url'] = 'admin_panel:room_list'
        return ctx

    def form_valid(self, form):
        r = super().form_valid(form)
        _log_action(self.request, 'update', 'Room', str(self.object), '')
        messages.success(self.request, 'Аудитория сохранена.')
        return r


class RoomDelete(AdminRequiredMixin, DeleteView):
    model = Room
    template_name = 'admin_panel/confirm_delete.html'
    success_url = reverse_lazy('admin_panel:room_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Room._meta.verbose_name
        ctx['list_url'] = 'admin_panel:room_list'
        return ctx

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        _log_action(request, 'delete', 'Room', str(obj), '')
        messages.success(request, 'Аудитория удалена.')
        return super().delete(request, *args, **kwargs)


class EventList(AdminRequiredMixin, ListView):
    model = Event
    template_name = 'admin_panel/list.html'
    context_object_name = 'object_list'
    paginate_by = 20

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        return _list_context(ctx, Event._meta.verbose_name_plural, 'admin_panel:event_create', 'admin_panel:event_update', 'admin_panel:event_delete', ['title', 'organizer', 'start_date', 'status'])


class EventCreate(AdminRequiredMixin, CreateView):
    model = Event
    template_name = 'admin_panel/form.html'
    fields = ['title', 'short_description', 'description', 'image', 'category', 'organizer', 'start_date', 'end_date',
              'format', 'building', 'room', 'location', 'online_link', 'online_platform', 'max_participants',
              'has_certificate', 'is_public', 'status']
    success_url = reverse_lazy('admin_panel:event_list')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Event._meta.verbose_name
        ctx['list_url'] = 'admin_panel:event_list'
        return ctx

    def form_valid(self, form):
        form.instance.current_participants = 0
        r = super().form_valid(form)
        _log_action(self.request, 'create', 'Event', str(self.object), '')
        messages.success(self.request, 'Мероприятие создано.')
        return r


class EventUpdate(AdminRequiredMixin, UpdateView):
    model = Event
    template_name = 'admin_panel/form.html'
    fields = ['title', 'short_description', 'description', 'image', 'category', 'organizer', 'start_date', 'end_date',
              'format', 'building', 'room', 'location', 'online_link', 'online_platform', 'max_participants',
              'current_participants', 'has_certificate', 'is_public', 'status']
    success_url = reverse_lazy('admin_panel:event_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Event._meta.verbose_name
        ctx['list_url'] = 'admin_panel:event_list'
        return ctx

    def form_valid(self, form):
        r = super().form_valid(form)
        _log_action(self.request, 'update', 'Event', str(self.object), '')
        messages.success(self.request, 'Мероприятие сохранено.')
        return r


class EventDelete(AdminRequiredMixin, DeleteView):
    model = Event
    template_name = 'admin_panel/confirm_delete.html'
    success_url = reverse_lazy('admin_panel:event_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Event._meta.verbose_name
        ctx['list_url'] = 'admin_panel:event_list'
        return ctx

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        _log_action(request, 'delete', 'Event', str(obj), '')
        messages.success(request, 'Мероприятие удалено.')
        return super().delete(request, *args, **kwargs)


class ApplicationList(AdminRequiredMixin, ListView):
    model = Application
    template_name = 'admin_panel/list.html'
    context_object_name = 'object_list'
    paginate_by = 20

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        return _list_context(ctx, Application._meta.verbose_name_plural, None, 'admin_panel:application_update', 'admin_panel:application_delete', ['event', 'participant', 'status', 'created_at'])


class ApplicationUpdate(AdminRequiredMixin, UpdateView):
    model = Application
    template_name = 'admin_panel/form.html'
    fields = ['event', 'participant', 'status', 'comment', 'ticket_type']
    success_url = reverse_lazy('admin_panel:application_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Application._meta.verbose_name
        ctx['list_url'] = 'admin_panel:application_list'
        return ctx

    def form_valid(self, form):
        r = super().form_valid(form)
        _log_action(self.request, 'update', 'Application', str(self.object), '')
        messages.success(self.request, 'Заявка сохранена.')
        return r


class ApplicationDelete(AdminRequiredMixin, DeleteView):
    model = Application
    template_name = 'admin_panel/confirm_delete.html'
    success_url = reverse_lazy('admin_panel:application_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Application._meta.verbose_name
        ctx['list_url'] = 'admin_panel:application_list'
        return ctx

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        _log_action(request, 'delete', 'Application', str(obj), '')
        messages.success(request, 'Заявка удалена.')
        return super().delete(request, *args, **kwargs)


class CertTemplateList(AdminRequiredMixin, ListView):
    model = CertificateTemplate
    template_name = 'admin_panel/list.html'
    context_object_name = 'object_list'
    paginate_by = 20

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        return _list_context(ctx, CertificateTemplate._meta.verbose_name_plural, None, 'admin_panel:certtemplate_update', 'admin_panel:certtemplate_delete', ['name', 'event', 'created_at'])


class CertTemplateUpdate(AdminRequiredMixin, UpdateView):
    model = CertificateTemplate
    template_name = 'admin_panel/form.html'
    fields = ['name', 'event', 'orientation', 'width', 'height', 'background_image',
              'show_participant_photo', 'photo_x', 'photo_y', 'photo_width', 'photo_height']
    success_url = reverse_lazy('admin_panel:certtemplate_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = CertificateTemplate._meta.verbose_name
        ctx['list_url'] = 'admin_panel:certtemplate_list'
        return ctx

    def form_valid(self, form):
        r = super().form_valid(form)
        _log_action(self.request, 'update', 'CertificateTemplate', str(self.object), '')
        messages.success(self.request, 'Шаблон сохранён.')
        return r


class CertTemplateDelete(AdminRequiredMixin, DeleteView):
    model = CertificateTemplate
    template_name = 'admin_panel/confirm_delete.html'
    success_url = reverse_lazy('admin_panel:certtemplate_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = CertificateTemplate._meta.verbose_name
        ctx['list_url'] = 'admin_panel:certtemplate_list'
        return ctx

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        _log_action(request, 'delete', 'CertificateTemplate', str(obj), '')
        messages.success(request, 'Шаблон удалён.')
        return super().delete(request, *args, **kwargs)


class CertificateList(AdminRequiredMixin, ListView):
    model = Certificate
    template_name = 'admin_panel/list.html'
    context_object_name = 'object_list'
    paginate_by = 20

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        return _list_context(ctx, Certificate._meta.verbose_name_plural, None, None, 'admin_panel:certificate_delete', ['certificate_number', 'event', 'participant', 'generated_at'])


class CertificateDelete(AdminRequiredMixin, DeleteView):
    model = Certificate
    template_name = 'admin_panel/confirm_delete.html'
    success_url = reverse_lazy('admin_panel:certificate_list')
    context_object_name = 'object'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name'] = Certificate._meta.verbose_name
        ctx['list_url'] = 'admin_panel:certificate_list'
        return ctx

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        _log_action(request, 'delete', 'Certificate', str(obj), '')
        messages.success(request, 'Сертификат удалён.')
        return super().delete(request, *args, **kwargs)


@login_required
@_admin_required
def backup_view(request):
    """Страница резервного копирования: экспорт данных (dumpdata) в JSON."""
    if request.method == 'POST' and request.POST.get('action') == 'download':
        from django.core.management import call_command
        from io import StringIO
        out = StringIO()
        try:
            call_command(
                'dumpdata',
                'users', 'events', 'certificates',
                '--natural-foreign', '--natural-primary',
                '--indent', '2',
                stdout=out,
            )
            data = out.getvalue()
        except Exception as e:
            messages.error(request, f'Ошибка экспорта: {e}')
            return redirect('admin_panel:backup')
        _log_action(request, 'backup', '', '', 'Экспорт данных (JSON)')
        response = HttpResponse(data, content_type='application/json; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="backup_{}.json"'.format(
            timezone.now().strftime('%Y%m%d_%H%M')
        )
        return response
    return render(request, 'admin_panel/backup.html')


class AdminLogsView(AdminRequiredMixin, ListView):
    model = AdminLog
    template_name = 'admin_panel/logs.html'
    context_object_name = 'log_list'
    paginate_by = 50

    def get(self, request, *args, **kwargs):
        from django.db.utils import ProgrammingError
        try:
            return super().get(request, *args, **kwargs)
        except ProgrammingError as e:
            if 'admin_panel_adminlog' in str(e) or 'не существует' in str(e):
                return render(request, self.template_name, {
                    'log_list': [],
                    'model_verbose_name_plural': 'Логи администратора',
                    'migration_needed': True,
                })
            raise

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['model_verbose_name_plural'] = 'Логи администратора'
        ctx.setdefault('migration_needed', False)
        return ctx
