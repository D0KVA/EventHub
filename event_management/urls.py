"""
Summary
-------
Корневые маршруты проекта: подключение URL-ов приложений и отдача media/static в режиме DEBUG.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('manage/', include('admin_panel.urls')),
    path('', include('events.urls')),
    path('users/', include('users.urls')),
    path('certificates/', include('certificates.urls')),
    path('calendar/', include('event_calendar.urls')),
    path('api/', include('api.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
