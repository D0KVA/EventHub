"""
Summary
-------
URL-ы приложения `certificates`: список, конструктор шаблонов, предпросмотр, генерация и скачивание PDF.
"""

from django.urls import path
from . import views

app_name = 'certificates'

urlpatterns = [
    path('', views.certificate_list, name='list'),
    path('my/', views.my_certificates, name='my_certificates'),
    path('builder/', views.certificate_builder, name='builder'),
    path('builder/<int:event_id>/', views.certificate_builder, name='builder'),
    path('preview/<int:template_id>/', views.preview_certificate, name='preview'),
    path('generate/<int:application_id>/', views.generate_certificate, name='generate'),
    path('download/<int:pk>/', views.download_certificate, name='download'),
    path('download-event/<int:event_id>/', views.download_my_certificate, name='download_my'),
    path('event/<int:event_id>/', views.event_certificates, name='event_certificates'),
]
