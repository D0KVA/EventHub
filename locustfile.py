"""
Нагрузочное тестирование (Locust): главная страница, каталог, API логин и список мероприятий.
Запуск: см. раздел «Как прогнать нагрузочные тесты» в README или ниже.
"""
import json
from locust import HttpUser, task, between


class WebUser(HttpUser):
    """Пользователь веб-интерфейса: открывает главную и каталог."""
    wait_time = between(1, 3)

    @task(3)
    def main_page(self):
        self.client.get("/")

    @task(2)
    def events_catalog(self):
        self.client.get("/events/")

    @task(1)
    def login_page(self):
        self.client.get("/users/login/")


class APIUser(HttpUser):
    """Пользователь API: логин и запрос списка мероприятий."""
    wait_time = between(0.5, 2)

    def on_start(self):
        """При старте пользователя — логин и сохранение токена."""
        response = self.client.post(
            "/api/login/",
            json={"email": "loadtest@example.com", "password": "loadtest123"},
            name="API login",
        )
        if response.status_code == 200:
            data = response.json()
            self.token = data.get("token")
        else:
            self.token = None

    @task(5)
    def list_events(self):
        if not self.token:
            return
        self.client.get(
            "/api/events/",
            headers={"Authorization": f"Token {self.token}"},
            name="API events list",
        )

    @task(1)
    def list_events_no_auth(self):
        """Проверка отказа без токена (ожидается 401)."""
        self.client.get("/api/events/", name="API events (no auth)")


class MixedLoadUser(HttpUser):
    """Смешанная нагрузка: и веб, и API."""
    wait_time = between(0.5, 2)

    @task(2)
    def main_page(self):
        self.client.get("/")

    @task(2)
    def events_page(self):
        self.client.get("/events/")

    @task(1)
    def api_login(self):
        self.client.post(
            "/api/login/",
            json={"email": "loadtest@example.com", "password": "loadtest123"},
            name="API login",
        )
