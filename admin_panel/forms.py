from django import forms
from django.contrib.auth.forms import UserCreationForm
from users.models import User


class AdminUserCreateForm(UserCreationForm):
    """Форма создания пользователя в панели администратора."""
    class Meta:
        model = User
        fields = [
            'username', 'email', 'password1', 'password2',
            'role', 'first_name', 'last_name', 'phone', 'is_active',
        ]
