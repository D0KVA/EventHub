"""
Summary
-------
Adds theme preference field to custom User model.
"""

from django.db import migrations, models
from django.utils.translation import gettext_lazy as _


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='theme',
            field=models.CharField(
                choices=[('light', _('Светлая')), ('dark', _('Тёмная'))],
                default='light',
                max_length=10,
                verbose_name=_('Тема оформления'),
            ),
        ),
    ]

