from django.urls import path
from . import views

app_name = 'event_calendar'

urlpatterns = [
    path('', views.calendar_view, name='calendar'),
    path('create/', views.create_calendar, name='create_calendar'),
    path('<int:pk>/edit/', views.edit_calendar, name='edit_calendar'),
    path('<int:pk>/delete/', views.delete_calendar, name='delete_calendar'),
    path('add-event/<int:event_id>/<int:calendar_id>/', views.add_event_to_calendar, name='add_event_to_calendar'),
    path('remove-event/<int:event_id>/<int:calendar_id>/', views.remove_event_from_calendar, name='remove_event_from_calendar'),
    path('event/<int:event_id>/schedule/', views.event_schedule, name='event_schedule'),
    path('event/<int:event_id>/schedule/create/', views.create_schedule, name='create_schedule'),
    path('schedule/<int:pk>/edit/', views.edit_schedule, name='edit_schedule'),
    path('schedule/<int:pk>/delete/', views.delete_schedule, name='delete_schedule'),
    path('schedule/<int:schedule_id>/attendance/', views.manage_attendance, name='manage_attendance'),
    path('attendance/<int:attendance_id>/check-in/', views.check_in_attendance, name='check_in_attendance'),
    path('attendance/<int:attendance_id>/check-out/', views.check_out_attendance, name='check_out_attendance'),
    path('<int:pk>/share/', views.share_calendar, name='share_calendar'),
    path('api/calendars/', views.calendar_list_api, name='calendar_list_api'),
    path('upcoming/', views.upcoming_events, name='upcoming_events'),
]
