
from datetime import datetime, time, timedelta

from route_calculator.models.route import Route
from route_calculator.repositories.route_repository import RouteRepository
from route_calculator.services.time_calculator import TimeCalculator


class RouteService:
    def __init__(self, repository: RouteRepository):
        self.repository = repository

    def start_route(
        self,
        route_number: str,
        clients: int,
        deadline_text: str,
        now: datetime | None = None,
    ) -> Route:
        current = now or datetime.now()
        route_number = route_number.strip()

        if not route_number:
            raise ValueError("Укажите номер рейса")

        if clients <= 0:
            raise ValueError("Количество клиентов должно быть больше нуля")

        try:
            deadline_time = time.fromisoformat(deadline_text.strip())
        except ValueError as exc:
            raise ValueError(
                "Введите конечное время в формате ЧЧ:ММ"
            ) from exc

        deadline = datetime.combine(current.date(), deadline_time)

        # Если время уже прошло или совпадает с текущим,
        # переносим дедлайн на следующий день.
        if deadline <= current:
            deadline += timedelta(days=1)

        if self.repository.get_active() is not None:
            raise ValueError("Сначала закройте текущий рейс")

        route = Route(
            id=None,
            route_number=route_number,
            started_at=current,
            deadline=deadline,
            initial_clients=clients,
            remaining_clients=clients,
        )

        return self.repository.create(route)

    def get_active_route(self) -> Route | None:
        return self.repository.get_active()

    def serve_one_client(self) -> Route:
        route = self._require_active()

        if route.remaining_clients == 0:
            raise ValueError("Все клиенты уже отмечены как обслуженные")

        route.remaining_clients -= 1
        self.repository.update(route)

        return route

    def change_deadline(
        self,
        deadline_text: str,
        now: datetime | None = None,
    ) -> Route:
        route = self._require_active()
        current = now or datetime.now()

        try:
            deadline_time = time.fromisoformat(deadline_text.strip())
        except ValueError as exc:
            raise ValueError(
                "Введите время в формате ЧЧ:ММ"
            ) from exc

        new_deadline = datetime.combine(current.date(), deadline_time)

        # Если новое время уже прошло или совпадает с текущим,
        # переносим дедлайн на следующий день.
        if new_deadline <= current:
            new_deadline += timedelta(days=1)

        route.deadline = new_deadline

        self.repository.update(route)

        return route

    def close_route(self, now: datetime | None = None) -> Route:
        route = self._require_active()
        current = now or datetime.now()

        route.final_average_seconds = (
            TimeCalculator.average_seconds_per_client(
                route.deadline,
                route.remaining_clients,
                current,
            )
        )

        route.closed_at = current

        self.repository.update(route)

        return route

    def _require_active(self) -> Route:
        route = self.repository.get_active()

        if route is None:
            raise ValueError("Нет открытого рейса")

        return route
