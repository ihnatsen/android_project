
import csv
from pathlib import Path

from route_calculator.repositories.route_repository import RouteRepository


class ReportService:
    def __init__(self, repository: RouteRepository):
        self.repository = repository

    @staticmethod
    def format_duration(seconds: int) -> str:
        seconds = max(0, int(seconds))

        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def export_csv(self, destination: Path) -> Path:
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)

        with destination.open(
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            writer = csv.writer(file, delimiter=";")

            writer.writerow([
                "Дата",
                "Номер рейса",
                "Начало",
                "Конечное время",
                "Клиентов изначально",
                "Осталось клиентов",
                "Закрытие",
                "Итоговое среднее доступное время (ЧЧ:ММ)"
            ])

            for route in self.repository.get_all():
                writer.writerow([
                    route.started_at.strftime("%Y-%m-%d"),
                    route.route_number,
                    route.started_at.strftime("%H:%M"),
                    route.deadline.strftime("%H:%M"),
                    route.initial_clients,
                    route.remaining_clients,
                    route.closed_at.strftime("%H:%M")
                    if route.closed_at else "",
                    self.format_duration(route.final_average_seconds)
                    if route.final_average_seconds is not None else "",
                ])

        return destination
