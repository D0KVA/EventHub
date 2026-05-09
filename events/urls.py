from django.urls import path
from . import views

app_name = 'events'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('faq/', views.faq_view, name='faq'),
    path('events/', views.EventListView.as_view(), name='list'),
    path('events/<int:pk>/', views.EventDetailView.as_view(), name='detail'),
    path('events/create/', views.EventCreateView.as_view(), name='create'),
    path('events/<int:pk>/edit/', views.EventUpdateView.as_view(), name='edit'),
    path('events/<int:pk>/delete/', views.EventDeleteView.as_view(), name='delete'),
    path('events/<int:pk>/apply/', views.create_application, name='apply'),
    path('events/<int:pk>/applications/', views.manage_applications, name='manage_applications'),
    path('applications/<int:application_id>/chat/', views.application_chat, name='application_chat'),
    path('organizer/', views.organizer_dashboard, name='organizer_dashboard'),
    path('my-applications/', views.my_applications, name='my_applications'),
    
    path('export/events/csv/', views.export_events_csv, name='export_events_csv'),
    path('export/events/excel/', views.export_events_excel, name='export_events_excel'),
    path('export/<int:event_id>/applications/csv/', views.export_applications_csv, name='export_applications_csv'),
    path('export/<int:event_id>/certificates/csv/', views.export_certificates_csv, name='export_certificates_csv'),

    path('api/rooms/by-building/', views.get_rooms_by_building, name='get_rooms_by_building'),
    path('api/rooms/check-availability/', views.check_room_availability, name='check_room_availability'),
    
    path('events/<int:event_id>/online/', views.online_player, name='online_player'),
    
    path('events/<int:event_id>/requirements/', views.manage_application_requirements, name='manage_requirements'),
    path('events/<int:event_id>/requirements/<int:requirement_id>/edit/', views.edit_application_requirement, name='edit_requirement'),
    path('events/<int:event_id>/requirements/<int:requirement_id>/delete/', views.delete_application_requirement, name='delete_requirement'),
]
