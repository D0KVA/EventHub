"""
Summary
-------
HTTP API для мобильного/веб-клиента: логин по токену, список мероприятий, заявки, сертификаты,
уведомления и профиль. Логирование запросов пишется в БД и не должно сохранять пароли/секреты.
"""

from django.shortcuts import get_object_or_404
from django.contrib.auth import authenticate
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Q, Count, Avg
from django.core.paginator import Paginator
from django.conf import settings
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.pagination import PageNumberPagination
import json
import time
import logging

from .models import APIKey, APILog, DeviceToken
from events.models import Event, Application, Rating, Review
from certificates.models import Certificate, CertificateTemplate
from users.models import User

logger = logging.getLogger(__name__)


class APIPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


def log_api_request(request, response_time, status_code, request_data=None, response_data=None):
    try:
        api_key = None
        if 'Authorization' in request.headers:
            token = request.headers['Authorization'].replace('Token ', '')
            api_key = APIKey.objects.filter(key=token).first()
        
        if isinstance(request_data, dict) and 'password' in request_data:
            request_data = {**request_data, 'password': '[redacted]'}

        APILog.objects.create(
            method=request.method,
            endpoint=request.path,
            status_code=status_code,
            response_time=response_time,
            user=request.user if request.user.is_authenticated else None,
            api_key=api_key,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            request_data=request_data or {},
            response_data=response_data or {}
        )
    except Exception as e:
        logger.error(f"Error logging API request: {e}")


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def api_key_required(view_func):
    def wrapper(request, *args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        if not api_key:
            return JsonResponse({'error': 'API ключ отсутствует'}, status=401)
        
        try:
            key_obj = APIKey.objects.get(key=api_key, is_active=True)
            request.api_key = key_obj
            request.user = key_obj.user
        except APIKey.DoesNotExist:
            return JsonResponse({'error': 'Неверный API ключ'}, status=401)
        
        return view_func(request, *args, **kwargs)
    return wrapper


@api_view(['POST'])
@permission_classes([])
def api_login(request):
    start_time = time.time()
    
    try:
        data = json.loads(request.body)
        email = data.get('email')
        password = data.get('password')
        device_token = data.get('device_token')
        device_type = data.get('device_type', 'web')
        device_name = data.get('device_name', '')
        
        if not email or not password:
            response_data = {'error': 'Email и пароль обязательны'}
            log_api_request(request, time.time() - start_time, 400, data, response_data)
            return JsonResponse(response_data, status=400)
        
        user = authenticate(request, username=email, password=password)
        if user is None:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            try:
                user_obj = User.objects.get(email=email)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None
        if user is not None:
            token, created = Token.objects.get_or_create(user=user)
            
            if device_token:
                DeviceToken.objects.update_or_create(
                    user=user,
                    token=device_token,
                    defaults={
                        'device_type': device_type,
                        'device_name': device_name,
                        'is_active': True
                    }
                )
            
            response_data = {
                'token': token.key,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'role': user.role,
                    'avatar': user.avatar.url if user.avatar else None
                }
            }
            
            log_api_request(request, time.time() - start_time, 200, data, response_data)
            return JsonResponse(response_data)
        else:
            response_data = {'error': 'Неверные учетные данные'}
            log_api_request(request, time.time() - start_time, 401, data, response_data)
            return JsonResponse(response_data, status=401)
            
    except json.JSONDecodeError:
        response_data = {'error': 'Неверный формат JSON'}
        log_api_request(request, time.time() - start_time, 400, request.body, response_data)
        return JsonResponse(response_data, status=400)
    except Exception as e:
        response_data = {'error': str(e)}
        log_api_request(request, time.time() - start_time, 500, request.body, response_data)
        return JsonResponse(response_data, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_events(request):
    """Получение списка мероприятий"""
    start_time = time.time()
    
    try:
        events = Event.objects.all()
        
        category = request.GET.get('category')
        status = request.GET.get('status', 'published')
        search = request.GET.get('search')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        if category:
            events = events.filter(category_id=category)
        
        if status:
            events = events.filter(status=status)
        
        if search:
            events = events.filter(
                Q(title__icontains=search) | 
                Q(description__icontains=search) |
                Q(location__icontains=search)
            )
        
        if start_date:
            events = events.filter(start_date__gte=start_date)
        
        if end_date:
            events = events.filter(end_date__lte=end_date)
        
        paginator = APIPagination()
        result_page = paginator.paginate_queryset(events, request)
        
        events_data = []
        for event in result_page:
            events_data.append({
                'id': event.id,
                'title': event.title,
                'description': event.description,
                'location': event.location,
                'start_date': event.start_date.isoformat(),
                'end_date': event.end_date.isoformat(),
                'max_participants': event.max_participants,
                'current_participants': event.current_participants,
                'status': event.status,
                'category': {
                    'id': event.category.id if event.category else None,
                    'name': event.category.name if event.category else None
                },
                'organizer': {
                    'id': event.organizer.id,
                    'username': event.organizer.username,
                    'first_name': event.organizer.first_name,
                    'last_name': event.organizer.last_name
                },
                'image': event.image.url if event.image else None,
                'average_rating': event.average_rating,
                'total_ratings': event.total_ratings,
                'can_register': event.can_register,
                'is_full': event.is_full
            })
        
        response_data = {
            'events': events_data,
            'count': events.count(),
            'next': paginator.get_next_link(),
            'previous': paginator.get_previous_link()
        }
        
        log_api_request(request, time.time() - start_time, 200, request.GET, response_data)
        return paginator.get_paginated_response(response_data)
        
    except Exception as e:
        response_data = {'error': str(e)}
        log_api_request(request, time.time() - start_time, 500, request.GET, response_data)
        return JsonResponse(response_data, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_event_detail(request, pk):
    """Детальная информация о мероприятии"""
    start_time = time.time()
    
    try:
        event = get_object_or_404(Event, pk=pk)
        
        user_application = None
        if request.user.is_authenticated:
            user_application = Application.objects.filter(
                event=event, 
                participant=request.user
            ).first()
        
        ratings = Rating.objects.filter(event=event)
        reviews = Review.objects.filter(event=event, is_public=True)
        
        event_data = {
            'id': event.id,
            'title': event.title,
            'description': event.description,
            'location': event.location,
            'start_date': event.start_date.isoformat(),
            'end_date': event.end_date.isoformat(),
            'max_participants': event.max_participants,
            'current_participants': event.current_participants,
            'status': event.status,
            'category': {
                'id': event.category.id if event.category else None,
                'name': event.category.name if event.category else None
            },
            'organizer': {
                'id': event.organizer.id,
                'username': event.organizer.username,
                'first_name': event.organizer.first_name,
                'last_name': event.organizer.last_name,
                'avatar': event.organizer.avatar.url if event.organizer.avatar else None
            },
            'image': event.image.url if event.image else None,
            'average_rating': event.average_rating,
            'total_ratings': event.total_ratings,
            'can_register': event.can_register,
            'is_full': event.is_full,
            'user_application': {
                'id': user_application.id,
                'status': user_application.status,
                'created_at': user_application.created_at.isoformat()
            } if user_application else None,
            'ratings': {
                'average': ratings.aggregate(avg=Avg('rating'))['avg'] or 0,
                'count': ratings.count()
            },
            'reviews': [
                {
                    'id': review.id,
                    'title': review.title,
                    'content': review.content,
                    'rating': (Rating.objects.filter(event=event, participant=review.participant).first().rating
                              if Rating.objects.filter(event=event, participant=review.participant).exists() else 0),
                    'participant': {
                        'username': review.participant.username,
                        'first_name': review.participant.first_name,
                        'last_name': review.participant.last_name
                    },
                    'created_at': review.created_at.isoformat()
                }
                for review in reviews.order_by('-created_at')[:10]
            ]
        }
        
        log_api_request(request, time.time() - start_time, 200, {}, event_data)
        return JsonResponse(event_data)
        
    except Exception as e:
        response_data = {'error': str(e)}
        log_api_request(request, time.time() - start_time, 500, {}, response_data)
        return JsonResponse(response_data, status=500)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_apply_event(request, pk):
    """Подача заявки на мероприятие"""
    start_time = time.time()
    
    try:
        event = get_object_or_404(Event, pk=pk)
        
        if not event.can_register:
            response_data = {'error': 'Регистрация на мероприятие закрыта'}
            log_api_request(request, time.time() - start_time, 400, {}, response_data)
            return JsonResponse(response_data, status=400)
        
        if event.is_full:
            response_data = {'error': 'Места на мероприятии закончились'}
            log_api_request(request, time.time() - start_time, 400, {}, response_data)
            return JsonResponse(response_data, status=400)
        
        existing_application = Application.objects.filter(
            event=event, 
            participant=request.user
        ).first()
        
        if existing_application:
            response_data = {'error': 'Вы уже подали заявку на это мероприятие'}
            log_api_request(request, time.time() - start_time, 400, {}, response_data)
            return JsonResponse(response_data, status=400)
        
        data = json.loads(request.body)
        application = Application.objects.create(
            event=event,
            participant=request.user,
            comment=data.get('comment', ''),
            status='pending'
        )
        
        response_data = {
            'id': application.id,
            'status': application.status,
            'message': 'Заявка успешно подана'
        }
        
        log_api_request(request, time.time() - start_time, 201, data, response_data)
        return JsonResponse(response_data, status=201)
        
    except Exception as e:
        response_data = {'error': str(e)}
        log_api_request(request, time.time() - start_time, 500, {}, response_data)
        return JsonResponse(response_data, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_my_applications(request):
    """Мои заявки"""
    start_time = time.time()
    
    try:
        applications = Application.objects.filter(participant=request.user)
        
        applications_data = []
        for app in applications:
            applications_data.append({
                'id': app.id,
                'event': {
                    'id': app.event.id,
                    'title': app.event.title,
                    'start_date': app.event.start_date.isoformat(),
                    'location': app.event.location
                },
                'status': app.status,
                'comment': app.comment,
                'created_at': app.created_at.isoformat()
            })
        
        response_data = {'applications': applications_data}
        
        log_api_request(request, time.time() - start_time, 200, {}, response_data)
        return JsonResponse(response_data)
        
    except Exception as e:
        response_data = {'error': str(e)}
        log_api_request(request, time.time() - start_time, 500, {}, response_data)
        return JsonResponse(response_data, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_my_certificates(request):
    """Мои сертификаты"""
    start_time = time.time()
    
    try:
        certificates = Certificate.objects.filter(participant=request.user)
        
        certificates_data = []
        for cert in certificates:
            certificates_data.append({
                'id': cert.id,
                'certificate_number': cert.certificate_number,
                'event': {
                    'id': cert.event.id,
                    'title': cert.event.title
                },
                'generated_at': cert.generated_at.isoformat(),
                'download_url': f'/api/certificates/{cert.id}/download/'
            })
        
        response_data = {'certificates': certificates_data}
        
        log_api_request(request, time.time() - start_time, 200, {}, response_data)
        return JsonResponse(response_data)
        
    except Exception as e:
        response_data = {'error': str(e)}
        log_api_request(request, time.time() - start_time, 500, {}, response_data)
        return JsonResponse(response_data, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_notifications(request):
    """Уведомления пользователя"""
    start_time = time.time()
    
    try:
        from notifications.models import Notification
        
        notifications = Notification.objects.filter(
            recipient=request.user
        ).order_by('-created_at')
        
        is_read = request.GET.get('is_read')
        if is_read is not None:
            notifications = notifications.filter(is_read=is_read.lower() == 'true')
        
        notifications_data = []
        for notif in notifications:
            notifications_data.append({
                'id': notif.id,
                'type': notif.type,
                'title': notif.title,
                'message': notif.message,
                'is_read': notif.is_read,
                'created_at': notif.created_at.isoformat(),
                'action_url': notif.action_url
            })
        
        response_data = {'notifications': notifications_data}
        
        log_api_request(request, time.time() - start_time, 200, request.GET, response_data)
        return JsonResponse(response_data)
        
    except Exception as e:
        response_data = {'error': str(e)}
        log_api_request(request, time.time() - start_time, 500, {}, response_data)
        return JsonResponse(response_data, status=500)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_mark_notification_read(request, pk):
    """Пометить уведомление как прочитанное"""
    start_time = time.time()
    
    try:
        from notifications.models import Notification
        
        notification = get_object_or_404(
            Notification, 
            pk=pk, 
            recipient=request.user
        )
        
        notification.mark_as_read()
        
        response_data = {'message': 'Уведомление отмечено как прочитанное'}
        
        log_api_request(request, time.time() - start_time, 200, {}, response_data)
        return JsonResponse(response_data)
        
    except Exception as e:
        response_data = {'error': str(e)}
        log_api_request(request, time.time() - start_time, 500, {}, response_data)
        return JsonResponse(response_data, status=500)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_register_device_token(request):
    """Регистрация токена устройства"""
    start_time = time.time()
    
    try:
        data = json.loads(request.body)
        token = data.get('token')
        device_type = data.get('device_type', 'web')
        device_name = data.get('device_name', '')
        
        if not token:
            response_data = {'error': 'Токен устройства обязателен'}
            log_api_request(request, time.time() - start_time, 400, data, response_data)
            return JsonResponse(response_data, status=400)
        
        device_token, created = DeviceToken.objects.update_or_create(
            user=request.user,
            token=token,
            defaults={
                'device_type': device_type,
                'device_name': device_name,
                'is_active': True
            }
        )
        
        response_data = {
            'message': 'Токен устройства успешно зарегистрирован',
            'created': created
        }
        
        log_api_request(request, time.time() - start_time, 200, data, response_data)
        return JsonResponse(response_data)
        
    except Exception as e:
        response_data = {'error': str(e)}
        log_api_request(request, time.time() - start_time, 500, {}, response_data)
        return JsonResponse(response_data, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_profile(request):
    """Профиль пользователя"""
    start_time = time.time()
    
    try:
        user = request.user
        
        profile_data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'role': user.role,
            'phone': user.phone,
            'avatar': user.avatar.url if user.avatar else None,
            'date_joined': user.date_joined.isoformat(),
            'statistics': {
                'events_count': Event.objects.filter(organizer=user).count(),
                'applications_count': Application.objects.filter(participant=user).count(),
                'certificates_count': Certificate.objects.filter(participant=user).count()
            }
        }
        
        log_api_request(request, time.time() - start_time, 200, {}, profile_data)
        return JsonResponse(profile_data)
        
    except Exception as e:
        response_data = {'error': str(e)}
        log_api_request(request, time.time() - start_time, 500, {}, response_data)
        return JsonResponse(response_data, status=500)
