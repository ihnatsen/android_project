
from datetime import datetime, time, timedelta

from route_calculator.models.route import Route
from route_calculator.repositories.route_repository import RouteRepository


class RouteService:

    def __init__(self, repository: RouteRepository):
        self.repository = repository

    def start_route(
        self,
        route_number: str,
        clients: int,
        deadline_text: str,
    ) -> Route:

        route_number = route_number.strip()

        if not route_number:
            raise ValueError("Укажите номер рейса.")

        if clients <= 0:
            raise ValueError(
                "Количество клиентов должно быть больше нуля."
            )

        if self.repository.get_active() is not None:
            raise ValueError(
                "Сначала необходимо закрыть текущий рейс."
            )

        if self.repository.exists_by_route_number(route_number):
            raise ValueError(
                f"Рейс с номером {route_number} уже существует."
            )

        try:
            deadline_time = time.fromisoformat(deadline_text)
        except ValueError:
            raise ValueError(
                "Введите конечное время в формате ЧЧ:ММ."
            )

        now = datetime.now()

        deadline = datetime.combine(
            now.date(),
            deadline_time,
        )

        # Если конечное время раньше текущего,
        # значит окончание рейса приходится на следующий день.
        if deadline <= now:
            deadline += timedelta(days=1)

        route = Route(
            id=None,
            route_number=route_number,
            started_at=now,
            deadline=deadline,
            initial_clients=clients,
            remaining_clients=clients,
        )

        self.repository.create(route)

        return route

    def get_active_route(self) -> Route | None:
        return self.repository.get_active()

    def serve_one_client(self) -> Route:
        route = self._require_active()

        if route.remaining_clients <= 0:
            raise ValueError(
                "Все клиенты уже обслужены."
            )

        route.remaining_clients -= 1

        self.repository.update(route)

        return route

    def change_deadline(self, deadline_text: str) -> Route:
        route = self._require_active()

        try:
            deadline_time = time.fromisoformat(deadline_text)
        except ValueError:
            raise ValueError(
                "Введите конечное время в формате ЧЧ:ММ."
            )

        now = datetime.now()

        deadline = datetime.combine(
            route.started_at.date(),
            deadline_time,
        )

        # Если время окончания меньше времени старта,
        # переносим окончание на следующий день.
        if deadline <= route.started_at:
            deadline += timedelta(days=1)

        # Если новое время уже прошло сегодня,
        # переносим его на следующий день.
        if deadline <= now and deadline.date() == now.date():
            deadline += timedelta(days=1)

        route.deadline = deadline

        self.repository.update(route)

        return route

    def close_route(
        self,
        now: datetime | None = None,
    ) -> Route:

        route = self._require_active()

        current = now or datetime.now()

        # Если дата закрытия оказалась раньше старта,
        # считаем, что закрытие произошло на следующий день.
        if current < route.started_at:
            current = datetime.combine(
                route.started_at.date() + timedelta(days=1),
                current.time(),
            )

        elapsed_seconds = (
            current - route.started_at
        ).total_seconds()

        # ФАКТИЧЕСКОЕ СРЕДНЕЕ ВРЕМЯ ДЛЯ CSV:
        # прошедшее время / первоначальное количество клиентов.
        route.final_average_seconds = int(
            elapsed_seconds / route.initial_clients
        )

        route.closed_at = current

        self.repository.update(route)

        return route

    def _require_active(self) -> Route:
        route = self.repository.get_active()

        if route is None:
            raise ValueError("Нет активного рейса.")

        return route
