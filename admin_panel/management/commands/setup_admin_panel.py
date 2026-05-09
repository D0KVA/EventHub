"""
Применяет миграции приложения admin_panel (создаёт таблицу логов и т.д.).
Запуск: python manage.py setup_admin_panel
"""
from django.core.management.base import BaseCommand
from django.core.management import call_command


class Command(BaseCommand):
    help = 'Применяет миграции admin_panel (таблица admin_panel_adminlog для логов)'

    def handle(self, *args, **options):
        call_command('migrate', 'admin_panel', verbosity=2)
        self.stdout.write(self.style.SUCCESS('Готово. Страница /manage/logs/ теперь должна работать.'))
