"""
Summary
-------
Команда для разработки: очищает БД (django flush) и создаёт тестовых пользователей для ролей.

Использование:
  python manage.py reset_demo

Пароль берётся из DEFAULT_USERS_PASSWORD.
"""

from django.core.management.base import BaseCommand
from django.core.management import call_command


class Command(BaseCommand):
    help = 'Сбрасывает данные БД и пересоздаёт тестовых пользователей'

    def handle(self, *args, **options):
        call_command('migrate', interactive=False, verbosity=0)
        call_command('flush', interactive=False)
        call_command('create_default_users', force=True)
        self.stdout.write(self.style.SUCCESS('Готово: БД очищена, тестовые пользователи созданы.'))

