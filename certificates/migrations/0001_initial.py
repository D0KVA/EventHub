"""Summary: initial migration for certificates app (part 1)."""

from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Certificate',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('certificate_number', models.CharField(max_length=50, unique=True, verbose_name='Номер сертификата')),
                ('generated_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата генерации')),
                ('pdf_file', models.FileField(upload_to='certificates/', verbose_name='PDF файл')),
            ],
            options={
                'verbose_name': 'Сертификат',
                'verbose_name_plural': 'Сертификаты',
            },
        ),
        migrations.CreateModel(
            name='CertificateTemplate',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, verbose_name='Название шаблона')),
                ('background_image', models.ImageField(upload_to='certificate_templates/', verbose_name='Фоновое изображение')),
                ('orientation', models.CharField(choices=[('portrait', 'Портрет'), ('landscape', 'Альбом')], default='landscape', max_length=20, verbose_name='Ориентация')),
                ('width', models.PositiveIntegerField(default=800, verbose_name='Ширина (px)')),
                ('height', models.PositiveIntegerField(default=600, verbose_name='Высота (px)')),
                ('text_elements', models.JSONField(default=dict, help_text='JSON с описанием текстовых элементов', verbose_name='Текстовые элементы')),
                ('show_participant_photo', models.BooleanField(default=False, verbose_name='Показать фото участника')),
                ('photo_x', models.PositiveIntegerField(default=0, verbose_name='X координата фото')),
                ('photo_y', models.PositiveIntegerField(default=0, verbose_name='Y координата фото')),
                ('photo_width', models.PositiveIntegerField(default=100, verbose_name='Ширина фото')),
                ('photo_height', models.PositiveIntegerField(default=100, verbose_name='Высота фото')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Дата обновления')),
            ],
            options={
                'verbose_name': 'Шаблон сертификата',
                'verbose_name_plural': 'Шаблоны сертификатов',
            },
        ),
    ]
