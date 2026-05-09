from django.urls import path
from . import views

app_name = 'admin_panel'

urlpatterns = [
    path('', views.AdminDashboardView.as_view(), name='dashboard'),
    path('backup/', views.backup_view, name='backup'),
    path('logs/', views.AdminLogsView.as_view(), name='logs'),

    path('users/', views.UserList.as_view(), name='user_list'),
    path('users/create/', views.UserCreate.as_view(), name='user_create'),
    path('users/<int:pk>/edit/', views.UserUpdate.as_view(), name='user_update'),
    path('users/<int:pk>/delete/', views.UserDelete.as_view(), name='user_delete'),

    path('categories/', views.CategoryList.as_view(), name='category_list'),
    path('categories/create/', views.CategoryCreate.as_view(), name='category_create'),
    path('categories/<int:pk>/edit/', views.CategoryUpdate.as_view(), name='category_update'),
    path('categories/<int:pk>/delete/', views.CategoryDelete.as_view(), name='category_delete'),

    path('buildings/', views.BuildingList.as_view(), name='building_list'),
    path('buildings/create/', views.BuildingCreate.as_view(), name='building_create'),
    path('buildings/<int:pk>/edit/', views.BuildingUpdate.as_view(), name='building_update'),
    path('buildings/<int:pk>/delete/', views.BuildingDelete.as_view(), name='building_delete'),

    path('rooms/', views.RoomList.as_view(), name='room_list'),
    path('rooms/create/', views.RoomCreate.as_view(), name='room_create'),
    path('rooms/<int:pk>/edit/', views.RoomUpdate.as_view(), name='room_update'),
    path('rooms/<int:pk>/delete/', views.RoomDelete.as_view(), name='room_delete'),

    path('events/', views.EventList.as_view(), name='event_list'),
    path('events/create/', views.EventCreate.as_view(), name='event_create'),
    path('events/<int:pk>/edit/', views.EventUpdate.as_view(), name='event_update'),
    path('events/<int:pk>/delete/', views.EventDelete.as_view(), name='event_delete'),

    path('applications/', views.ApplicationList.as_view(), name='application_list'),
    path('applications/<int:pk>/edit/', views.ApplicationUpdate.as_view(), name='application_update'),
    path('applications/<int:pk>/delete/', views.ApplicationDelete.as_view(), name='application_delete'),

    path('cert-templates/', views.CertTemplateList.as_view(), name='certtemplate_list'),
    path('cert-templates/<int:pk>/edit/', views.CertTemplateUpdate.as_view(), name='certtemplate_update'),
    path('cert-templates/<int:pk>/delete/', views.CertTemplateDelete.as_view(), name='certtemplate_delete'),

    path('certificates/', views.CertificateList.as_view(), name='certificate_list'),
    path('certificates/<int:pk>/delete/', views.CertificateDelete.as_view(), name='certificate_delete'),
]
