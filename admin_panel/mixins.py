from django.contrib.auth.mixins import UserPassesTestMixin, LoginRequiredMixin


class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Доступ только для пользователей с ролью администратор."""

    def test_func(self):
        return getattr(self.request.user, 'is_admin', False)
