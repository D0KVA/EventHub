"""
Summary
-------
URL-ы приложения `api`: токенная аутентификация и эндпоинты данных (мероприятия/заявки/сертификаты/уведомления/профиль).
"""

from django.urls import path
from . import views

app_name = 'api'

urlpatterns = [
    path('login/', views.api_login, name='login'),
    
    path('events/', views.api_events, name='events'),
    path('events/<int:pk>/', views.api_event_detail, name='event_detail'),
    path('events/<int:pk>/apply/', views.api_apply_event, name='apply_event'),
    
    path('my-applications/', views.api_my_applications, name='my_applications'),
    
    path('my-certificates/', views.api_my_certificates, name='my_certificates'),
    
    path('notifications/', views.api_notifications, name='notifications'),
    path('notifications/<int:pk>/read/', views.api_mark_notification_read, name='mark_notification_read'),
    
    path('profile/', views.api_profile, name='profile'),
    
    path('register-device/', views.api_register_device_token, name='register_device'),
]
