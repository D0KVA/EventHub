"""
Создание трёх основных пользователей: администратор, организатор, участник.
Пароль берётся из переменной окружения DEFAULT_USERS_PASSWORD (для dev).

Запуск: python manage.py create_default_users
"""
import os
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()

DEFAULT_PASSWORD = os.environ.get('DEFAULT_USERS_PASSWORD', 'change-me-now')

USERS = [
    {
        'username': 'admin',
        'email': 'admin@example.com',
        'first_name': 'Администратор',
        'last_name': 'Системы',
        'role': 'admin',
        'is_staff': True,
        'is_superuser': True,
    },
    {
        'username': 'organizer',
        'email': 'organizer@example.com',
        'first_name': 'Иван',
        'last_name': 'Организаторов',
        'role': 'organizer',
        'is_staff': False,
        'is_superuser': False,
    },
    {
        'username': 'participant',
        'email': 'participant@example.com',
        'first_name': 'Мария',
        'last_name': 'Участникова',
        'role': 'participant',
        'is_staff': False,
        'is_superuser': False,
    },
]


class Command(BaseCommand):
    help = 'Создаёт трёх основных пользователей: admin, organizer, participant (пароль из DEFAULT_USERS_PASSWORD)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Пересоздать пользователей (сбросить пароль на admin123), если они уже есть',
        )

    def handle(self, *args, **options):
        for data in USERS:
            username = data['username']
            role = data.pop('role')
            is_staff = data.pop('is_staff')
            is_superuser = data.pop('is_superuser')

            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    **data,
                    'role': role,
                    'is_staff': is_staff,
                    'is_superuser': is_superuser,
                },
            )
            if created:
                user.set_password(DEFAULT_PASSWORD)
                user.role = role
                user.is_staff = is_staff
                user.is_superuser = is_superuser
                user.save()
                self.stdout.write(self.style.SUCCESS(f'Создан: {username} ({user.get_role_display()})'))
            else:
                if options['force']:
                    user.set_password(DEFAULT_PASSWORD)
                    user.role = role
                    user.is_staff = is_staff
                    user.is_superuser = is_superuser
                    user.email = data.get('email', user.email)
                    user.first_name = data.get('first_name', user.first_name)
                    user.last_name = data.get('last_name', user.last_name)
                    user.save()
                    self.stdout.write(self.style.WARNING(f'Обновлён (пароль сброшен): {username}'))
                else:
                    self.stdout.write(self.style.NOTICE(f'Уже существует: {username}'))

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('Пароль для всех: %s' % DEFAULT_PASSWORD))
        self.stdout.write('Логины: admin, organizer, participant')
