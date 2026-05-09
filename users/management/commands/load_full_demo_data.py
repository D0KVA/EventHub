"""
Создаёт расширенные demo-данные для ручной проверки всех модулей и ролей.

Запуск:
  python manage.py load_full_demo_data
"""

from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from certificates.models import Certificate, CertificateTemplate
from event_calendar.models import Calendar, CalendarEvent, EventAttendance, EventSchedule
from events.models import (
    Application,
    ApplicationData,
    ApplicationRequirement,
    Building,
    Category,
    Event,
    Rating,
    Review,
    Room,
)
from notifications.models import Notification, NotificationPreference
from users.models import User


class Command(BaseCommand):
    help = "Создаёт расширенные demo-данные для ролей admin/organizer/participant и всех модулей проекта"

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Удалить существующие demo-данные (кроме пользователей) перед созданием",
        )
        parser.add_argument(
            "--password",
            default="DemoPass123!",
            help="Пароль для demo-пользователей (если создаются/обновляются)",
        )

    def handle(self, *args, **options):
        password = options["password"]
        now = timezone.now()

        users = self._prepare_users(password)
        organizer = users["organizer"]
        participant = users["participant"]
        participant2 = users["participant2"]

        if options["clear"]:
            self._clear_demo_data()
            self.stdout.write(self.style.WARNING("Существующие demo-данные очищены."))

        category, _ = Category.objects.get_or_create(
            name="Демо категория",
            defaults={"description": "Категория для проверки функционала"},
        )
        building, room = self._prepare_location()

        demo_title_map = {
            "Demo Future Offline Event": "Демо: будущее офлайн-мероприятие",
            "Demo Ongoing Online Event": "Демо: текущее онлайн-мероприятие",
            "Demo Completed Hybrid Event": "Демо: завершённое гибридное мероприятие",
        }
        for old_title, new_title in demo_title_map.items():
            Event.objects.filter(title=old_title).update(title=new_title)

        future_event, _ = Event.objects.update_or_create(
            title="Демо: будущее офлайн-мероприятие",
            defaults={
                "description": "Офлайн мероприятие для проверки регистраций и заявок.",
                "short_description": "Тестовое офлайн мероприятие",
                "category": category,
                "organizer": organizer,
                "start_date": now + timedelta(days=3),
                "end_date": now + timedelta(days=3, hours=2),
                "format": "offline",
                "building": building,
                "room": room,
                "location": "Главный корпус, вход 2",
                "max_participants": 40,
                "current_participants": 1,
                "status": "published",
                "has_certificate": True,
                "is_public": True,
                "is_time_limited": True,
                "registration_closes_minutes": 30,
                "ticket_types": ["Участник", "Слушатель", "VIP"],
            },
        )

        ongoing_event, _ = Event.objects.update_or_create(
            title="Демо: текущее онлайн-мероприятие",
            defaults={
                "description": "Онлайн мероприятие, чтобы проверить отображение статуса ongoing.",
                "short_description": "Тестовое онлайн мероприятие",
                "category": category,
                "organizer": organizer,
                "start_date": now - timedelta(hours=1),
                "end_date": now + timedelta(hours=2),
                "format": "online",
                "online_link": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "online_platform": "YouTube",
                "max_participants": 100,
                "current_participants": 2,
                "status": "ongoing",
                "has_certificate": False,
                "is_public": True,
                "ticket_types": ["Участие"],
            },
        )

        completed_event, _ = Event.objects.update_or_create(
            title="Демо: завершённое гибридное мероприятие",
            defaults={
                "description": "Гибридное завершённое мероприятие для отзывов и сертификатов.",
                "short_description": "Тестовое гибридное завершённое мероприятие",
                "category": category,
                "organizer": organizer,
                "start_date": now - timedelta(days=10, hours=2),
                "end_date": now - timedelta(days=10),
                "format": "hybrid",
                "building": building,
                "room": room,
                "online_link": "https://meet.example.com/demo-room",
                "online_platform": "Meet",
                "max_participants": 60,
                "current_participants": 2,
                "status": "completed",
                "has_certificate": True,
                "is_public": True,
                "ticket_types": ["Участие", "Докладчик"],
            },
        )

        full_name_req, _ = ApplicationRequirement.objects.update_or_create(
            event=future_event,
            name="ФИО",
            defaults={
                "requirement_type": "text",
                "description": "Введите полное имя",
                "is_required": True,
                "order": 1,
            },
        )
        phone_req, _ = ApplicationRequirement.objects.update_or_create(
            event=future_event,
            name="Телефон",
            defaults={
                "requirement_type": "phone",
                "description": "Контактный номер",
                "is_required": True,
                "order": 2,
            },
        )

        accepted_app, _ = Application.objects.update_or_create(
            event=future_event,
            participant=participant,
            defaults={
                "status": "accepted",
                "comment": "Хочу участвовать лично",
                "ticket_type": "Участник",
            },
        )
        pending_app, _ = Application.objects.update_or_create(
            event=future_event,
            participant=participant2,
            defaults={
                "status": "pending",
                "comment": "Готов присоединиться как слушатель",
                "ticket_type": "Слушатель",
            },
        )

        ApplicationData.objects.update_or_create(
            application=accepted_app,
            requirement=full_name_req,
            defaults={"value": "Иванов Иван Иванович"},
        )
        ApplicationData.objects.update_or_create(
            application=accepted_app,
            requirement=phone_req,
            defaults={"value": "+79990001122"},
        )

        Rating.objects.update_or_create(
            event=completed_event,
            participant=participant,
            defaults={"rating": 5, "comment": "Отличная организация"},
        )
        Review.objects.update_or_create(
            event=completed_event,
            participant=participant2,
            defaults={
                "title": "Полезное мероприятие",
                "content": "Понравилась программа и спикеры.",
                "is_public": True,
            },
        )

        organizer_calendar, _ = Calendar.objects.get_or_create(
            owner=organizer,
            name="Календарь организатора",
            defaults={"is_default": True, "is_public": False},
        )
        participant_calendar, _ = Calendar.objects.get_or_create(
            owner=participant,
            name="Календарь участника",
            defaults={"is_default": True, "is_public": False},
        )

        CalendarEvent.objects.update_or_create(
            calendar=organizer_calendar,
            event=future_event,
            defaults={
                "start_time": future_event.start_date,
                "end_time": future_event.end_date,
                "reminder_time": 60,
                "notes": "Подготовить регистрацию и оборудование",
            },
        )
        CalendarEvent.objects.update_or_create(
            calendar=participant_calendar,
            event=future_event,
            defaults={
                "start_time": future_event.start_date,
                "end_time": future_event.end_date,
                "reminder_time": 30,
                "notes": "Не забыть взять пропуск",
            },
        )

        schedule, _ = EventSchedule.objects.update_or_create(
            event=future_event,
            title="Регистрация участников",
            defaults={
                "description": "Выдача бейджей и welcome-kit",
                "start_time": future_event.start_date - timedelta(minutes=30),
                "end_time": future_event.start_date,
                "location": "Холл корпуса",
                "speaker": "",
                "max_participants": 50,
                "current_participants": 1,
                "is_required": True,
            },
        )
        EventAttendance.objects.update_or_create(
            schedule=schedule,
            participant=participant,
            defaults={"attended": False, "notes": "Ожидается"},
        )

        template = self._prepare_certificate_template(completed_event)
        self._prepare_certificate(completed_event, participant, template)

        self._prepare_notifications(
            organizer=organizer,
            participant=participant,
            participant2=participant2,
            future_event=future_event,
            ongoing_event=ongoing_event,
            accepted_app=accepted_app,
            pending_app=pending_app,
        )

        self.stdout.write(self.style.SUCCESS("Расширенные demo-данные успешно созданы."))
        self.stdout.write("")
        self.stdout.write("Пользователи для входа:")
        self.stdout.write("  admin / admin@example.com")
        self.stdout.write("  organizer / organizer@example.com")
        self.stdout.write("  participant / participant@example.com")
        self.stdout.write("  participant2 / participant2@example.com")
        self.stdout.write(f"Пароль для всех: {password}")

    def _prepare_users(self, password):
        data = {
            "admin": {
                "email": "admin@example.com",
                "role": "admin",
                "is_staff": True,
                "is_superuser": True,
                "first_name": "Админ",
                "last_name": "Системный",
            },
            "organizer": {
                "email": "organizer@example.com",
                "role": "organizer",
                "is_staff": False,
                "is_superuser": False,
                "first_name": "Ольга",
                "last_name": "Организаторова",
            },
            "participant": {
                "email": "participant@example.com",
                "role": "participant",
                "is_staff": False,
                "is_superuser": False,
                "first_name": "Павел",
                "last_name": "Участников",
            },
            "participant2": {
                "email": "participant2@example.com",
                "role": "participant",
                "is_staff": False,
                "is_superuser": False,
                "first_name": "Анна",
                "last_name": "Тестова",
            },
        }

        users = {}
        for username, attrs in data.items():
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": attrs["email"],
                    "role": attrs["role"],
                    "is_staff": attrs["is_staff"],
                    "is_superuser": attrs["is_superuser"],
                    "first_name": attrs["first_name"],
                    "last_name": attrs["last_name"],
                },
            )
            if created:
                user.set_password(password)
            else:
                user.email = attrs["email"]
                user.role = attrs["role"]
                user.is_staff = attrs["is_staff"]
                user.is_superuser = attrs["is_superuser"]
                user.first_name = attrs["first_name"]
                user.last_name = attrs["last_name"]
                user.set_password(password)
            user.save()
            users[username] = user
        return users

    def _prepare_location(self):
        building, _ = Building.objects.get_or_create(
            name="Демо корпус",
            defaults={
                "address": "г. Москва, ул. Тестовая, 10",
                "description": "Тестовый корпус для демонстрации",
                "is_active": True,
            },
        )
        room, _ = Room.objects.get_or_create(
            building=building,
            name="Демо аудитория 101",
            defaults={"capacity": 80, "floor": "1", "is_active": True},
        )
        return building, room

    def _prepare_certificate_template(self, event):
        background = SimpleUploadedFile(
            "demo_background.png",
            b"\x89PNG\r\n\x1a\n",
            content_type="image/png",
        )
        template, _ = CertificateTemplate.objects.update_or_create(
            event=event,
            defaults={
                "name": "Шаблон сертификата (Demo)",
                "background_image": background,
                "orientation": "landscape",
                "width": 1200,
                "height": 900,
                "text_elements": {
                    "title": {
                        "x": 300,
                        "y": 150,
                        "fontSize": 42,
                        "text": "СЕРТИФИКАТ",
                    },
                    "participant_name": {
                        "x": 250,
                        "y": 420,
                        "fontSize": 32,
                        "text": "{{ participant_name }}",
                    },
                },
                "show_participant_photo": False,
            },
        )
        return template

    def _prepare_certificate(self, event, participant, template):
        pdf = SimpleUploadedFile(
            "demo_certificate.pdf",
            b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF",
            content_type="application/pdf",
        )
        Certificate.objects.update_or_create(
            event=event,
            participant=participant,
            defaults={
                "template": template,
                "certificate_number": f"DEMO-{event.pk}-{participant.pk}",
                "pdf_file": pdf,
            },
        )

    def _prepare_notifications(
        self,
        organizer,
        participant,
        participant2,
        future_event,
        ongoing_event,
        accepted_app,
        pending_app,
    ):
        for user in (organizer, participant, participant2):
            NotificationPreference.objects.get_or_create(user=user)

        Notification.objects.update_or_create(
            recipient=participant,
            type="application_accepted",
            title="Заявка принята",
            defaults={
                "message": "Ваша заявка на мероприятие принята.",
                "event": future_event,
                "application": accepted_app,
            },
        )
        Notification.objects.update_or_create(
            recipient=organizer,
            type="new_application",
            title="Новая заявка",
            defaults={
                "message": "Поступила новая заявка на участие.",
                "event": future_event,
                "application": pending_app,
            },
        )
        Notification.objects.update_or_create(
            recipient=participant2,
            type="event_reminder",
            title="Напоминание о событии",
            defaults={
                "message": "Событие скоро начнётся.",
                "event": ongoing_event,
            },
        )

    def _clear_demo_data(self):
        Notification.objects.all().delete()
        EventAttendance.objects.all().delete()
        EventSchedule.objects.all().delete()
        CalendarEvent.objects.all().delete()
        Calendar.objects.all().delete()
        ApplicationData.objects.all().delete()
        ApplicationRequirement.objects.all().delete()
        Application.objects.all().delete()
        Rating.objects.all().delete()
        Review.objects.all().delete()
        Certificate.objects.all().delete()
        CertificateTemplate.objects.all().delete()
        Event.objects.all().delete()
        Category.objects.filter(name="Демо категория").delete()
        Room.objects.filter(name="Демо аудитория 101").delete()
        Building.objects.filter(name="Демо корпус").delete()
