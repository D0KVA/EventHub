"""
Загрузка тестовых зданий и аудиторий.
При выборе здания в форме создания/редактирования мероприятия список аудиторий подгружается по API.

Запуск: python manage.py load_test_venues
"""
from django.core.management.base import BaseCommand
from events.models import Building, Room


class Command(BaseCommand):
    help = 'Создаёт тестовые здания и аудитории для каскадного выбора (здание → аудитория)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Удалить все здания и аудитории перед созданием (осторожно!)',
        )

    def handle(self, *args, **options):
        if options['clear']:
            Room.objects.all().delete()
            Building.objects.all().delete()
            self.stdout.write(self.style.WARNING('Существующие здания и аудитории удалены.'))

        data = [
            {
                'building': {
                    'name': 'Главный корпус',
                    'address': 'ул. Университетская, 1',
                    'description': 'Основное здание университета',
                },
                'rooms': [
                    ('Актовый зал', 200, '1'),
                    ('Аудитория 101', 50, '1'),
                    ('Аудитория 102', 45, '1'),
                    ('Аудитория 201', 60, '2'),
                    ('Конференц-зал', 80, '2'),
                ],
            },
            {
                'building': {
                    'name': 'Корпус Б (научный)',
                    'address': 'ул. Университетская, 3',
                    'description': 'Научный корпус, лаборатории и лекционные залы',
                },
                'rooms': [
                    ('Лекторий 1', 120, '1'),
                    ('Лекторий 2', 100, '1'),
                    ('Семинарская А', 30, '2'),
                    ('Семинарская Б', 25, '2'),
                    ('Компьютерный класс', 24, '2'),
                ],
            },
            {
                'building': {
                    'name': 'Спортивный комплекс',
                    'address': 'ул. Спортивная, 5',
                    'description': 'Зал для массовых мероприятий и соревнований',
                },
                'rooms': [
                    ('Большой зал', 500, '1'),
                    ('Малый зал', 100, '1'),
                    ('Раздевалка-презентация', 40, '1'),
                ],
            },
        ]

        created_buildings = 0
        created_rooms = 0

        for item in data:
            b_data = item['building']
            building, created = Building.objects.get_or_create(
                name=b_data['name'],
                defaults={
                    'address': b_data['address'],
                    'description': b_data.get('description', ''),
                    'is_active': True,
                },
            )
            if created:
                created_buildings += 1

            for name, capacity, floor in item['rooms']:
                room, room_created = Room.objects.get_or_create(
                    building=building,
                    name=name,
                    defaults={
                        'capacity': capacity,
                        'floor': floor,
                        'is_active': True,
                    },
                )
                if room_created:
                    created_rooms += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Готово: зданий создано {created_buildings}, аудиторий создано {created_rooms}. '
                'При выборе здания в форме мероприятия список аудиторий будет подгружаться автоматически.'
            )
        )
