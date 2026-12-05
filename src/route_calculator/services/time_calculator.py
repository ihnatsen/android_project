
from datetime import datetime, timedelta


class TimeCalculator:
    @staticmethod
    def average_seconds_per_client(
        deadline: datetime,
        remaining_clients: int,
        now: datetime | None = None,
    ) -> int:

        if remaining_clients < 0:
            raise ValueError(
                "Количество клиентов не может быть отрицательным"
            )

        if remaining_clients == 0:
            return 0

        current_time = now or datetime.now()

        # Если дедлайн уже прошёл, переносим его на следующий день.
        if deadline <= current_time:
            deadline += timedelta(days=1)

        seconds_left = int(
            (deadline - current_time).total_seconds()
        )

        return seconds_left // remaining_clients
