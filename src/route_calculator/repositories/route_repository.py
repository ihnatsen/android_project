
from datetime import datetime, date

from route_calculator.database.connection import Database
from route_calculator.models.route import Route


class RouteRepository:
    def __init__(self, database: Database):
        self.database = database

    @staticmethod
    def _to_route(row) -> Route:
        return Route(
            id=row["id"],
            route_number=row["route_number"],
            started_at=datetime.fromisoformat(row["started_at"]),
            deadline=datetime.fromisoformat(row["deadline"]),
            initial_clients=row["initial_clients"],
            remaining_clients=row["remaining_clients"],
            closed_at=(
                datetime.fromisoformat(row["closed_at"])
                if row["closed_at"] else None
            ),
            final_average_seconds=row["final_average_seconds"],
        )

    def exists_by_route_number(self, route_number: str) -> bool:
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT 1
                FROM routes
                WHERE TRIM(LOWER(route_number)) = TRIM(LOWER(?))
                LIMIT 1
                """,
                (route_number.strip(),),
            ).fetchone()

        return row is not None

    def create(self, route: Route) -> Route:
        with self.database.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO routes (
                    route_number, started_at, deadline,
                    initial_clients, remaining_clients
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    route.route_number,
                    route.started_at.isoformat(),
                    route.deadline.isoformat(),
                    route.initial_clients,
                    route.remaining_clients,
                ),
            )
            route.id = cursor.lastrowid

        return route

    def update(self, route: Route) -> None:
        if route.id is None:
            raise ValueError("Нельзя обновить рейс без id")

        with self.database.connect() as connection:
            connection.execute(
                """
                UPDATE routes
                SET deadline = ?, remaining_clients = ?,
                    closed_at = ?, final_average_seconds = ?
                WHERE id = ?
                """,
                (
                    route.deadline.isoformat(),
                    route.remaining_clients,
                    route.closed_at.isoformat() if route.closed_at else None,
                    route.final_average_seconds,
                    route.id,
                ),
            )

    def get_active(self) -> Route | None:
        with self.database.connect() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM routes
                WHERE closed_at IS NULL
                ORDER BY id DESC
                LIMIT 1
                """
            ).fetchone()

        return self._to_route(row) if row else None

    def get_all(self) -> list[Route]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM routes
                ORDER BY started_at DESC, id DESC
                """
            ).fetchall()

        return [self._to_route(row) for row in rows]

    def get_by_date_range(
        self,
        start_date: date,
        end_date: date,
    ) -> list[Route]:
        if start_date > end_date:
            raise ValueError(
                "Начальная дата не может быть позже конечной."
            )

        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM routes
                WHERE date(started_at) >= date(?)
                  AND date(started_at) <= date(?)
                ORDER BY started_at DESC, id DESC
                """,
                (
                    start_date.isoformat(),
                    end_date.isoformat(),
                ),
            ).fetchall()

        return [self._to_route(row) for row in rows]
