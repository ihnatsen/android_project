
import asyncio
from pathlib import Path
from datetime import datetime, date

import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW

from route_calculator.database.connection import Database
from route_calculator.repositories.route_repository import RouteRepository
from route_calculator.services.route_service import RouteService
from route_calculator.services.report_service import ReportService


def format_duration(seconds: int) -> str:
    seconds = max(0, int(seconds))

    minutes, remaining_seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)

    if hours:
        return f"{hours} ч {minutes} мин"

    return f"{minutes} мин {remaining_seconds:02d} сек"


class RouteCalculatorApp(toga.App):

    def startup(self):
        data_dir = Path(self.paths.data)
        database = Database(data_dir / "routes.sqlite3")

        self.repository = RouteRepository(database)
        self.route_service = RouteService(self.repository)
        self.report_service = ReportService(self.repository)

        self.export_temp_path = (
            Path(self.paths.cache) / "routes_report.csv"
        )

        self.history_filter_start = None
        self.history_filter_end = None

        # Новый рейс
        self.route_number_input = toga.TextInput(
            placeholder="Например, 125",
            style=Pack(flex=1),
        )

        self.clients_input = toga.NumberInput(
            min=1,
            value=10,
            style=Pack(flex=1),
        )

        self.deadline_input = toga.TextInput(
            value="18:00",
            placeholder="ЧЧ:ММ",
            style=Pack(flex=1),
        )

        # Статус
        self.status_label = toga.Label(
            "Создайте новый рейс.",
            style=Pack(padding=(8, 0)),
        )

        # Информация о рейсе
        self.route_number_value = toga.Label(
            "—",
            style=Pack(color="#2684E8", font_weight="bold"),
        )

        self.date_value = toga.Label(
            "—",
            style=Pack(color="#2684E8", font_weight="bold"),
        )

        self.clients_value = toga.Label(
            "—",
            style=Pack(color="#2684E8", font_weight="bold"),
        )

        self.deadline_value = toga.Label(
            "—",
            style=Pack(color="#2684E8", font_weight="bold"),
        )

        self.average_title = toga.Label(
            "Среднее доступное время на клиента:",
            style=Pack(padding=(8, 0, 0, 0)),
        )

        self.average_label = toga.Label(
            "—",
            style=Pack(
                padding=(0, 0, 8, 0),
                color="red",
                font_size=20,
                font_weight="bold",
            ),
        )

        # Фильтр истории
        self.history_start_input = toga.TextInput(
            placeholder="ГГГГ-ММ-ДД",
            style=Pack(flex=1),
        )

        self.history_end_input = toga.TextInput(
            placeholder="ГГГГ-ММ-ДД",
            style=Pack(flex=1),
        )

        self.history_label = toga.Label(
            "История рейсов появится здесь после закрытия рейсов.",
            style=Pack(padding=(8, 0)),
        )

        # Кнопки
        start_button = toga.Button(
            "Начать рейс",
            on_press=self.start_route,
            style=Pack(flex=1, padding=4),
        )

        minus_button = toga.Button(
            "−1 клиент",
            on_press=self.serve_client,
            style=Pack(flex=1, padding=4),
        )

        update_time_button = toga.Button(
            "Изменить время",
            on_press=self.change_deadline,
            style=Pack(flex=1, padding=4),
        )

        refresh_button = toga.Button(
            "Пересчитать",
            on_press=self.refresh_active,
            style=Pack(flex=1, padding=4),
        )

        close_button = toga.Button(
            "Закрыть рейс",
            on_press=self.close_route,
            style=Pack(flex=1, padding=4),
        )

        apply_filter_button = toga.Button(
            "Применить",
            on_press=self.apply_history_filter,
            style=Pack(flex=1, padding=4),
        )

        reset_filter_button = toga.Button(
            "Сбросить",
            on_press=self.reset_history_filter,
            style=Pack(flex=1, padding=4),
        )

        export_button = toga.Button(
            "Экспорт CSV",
            on_press=self.export_report,
            style=Pack(flex=1, padding=4),
        )

        # Интерфейс
        content = toga.Box(
            style=Pack(direction=COLUMN, padding=12),
            children=[
                toga.Label(
                    "Новый рейс",
                    style=Pack(padding=(4, 0)),
                ),

                toga.Label("Номер рейса"),
                self.route_number_input,

                toga.Label("Количество клиентов"),
                self.clients_input,

                toga.Label("Конечное время (ЧЧ:ММ)"),
                self.deadline_input,

                start_button,

                toga.Divider(),

                toga.Label(
                    "Текущий рейс",
                    style=Pack(padding=(4, 0)),
                ),

                toga.Box(
                    style=Pack(direction=ROW, padding=(2, 0)),
                    children=[
                        toga.Label("Рейс № "),
                        self.route_number_value,
                    ],
                ),

                toga.Box(
                    style=Pack(direction=ROW, padding=(2, 0)),
                    children=[
                        toga.Label("Дата: "),
                        self.date_value,
                    ],
                ),

                toga.Box(
                    style=Pack(direction=ROW, padding=(2, 0)),
                    children=[
                        toga.Label("Клиентов осталось: "),
                        self.clients_value,
                    ],
                ),

                toga.Box(
                    style=Pack(direction=ROW, padding=(2, 0)),
                    children=[
                        toga.Label("Конечное время: "),
                        self.deadline_value,
                    ],
                ),

                self.average_title,
                self.average_label,

                toga.Box(
                    style=Pack(direction=ROW, padding=2),
                    children=[
                        minus_button,
                        refresh_button,
                    ],
                ),

                toga.Box(
                    style=Pack(direction=ROW, padding=2),
                    children=[
                        update_time_button,
                        close_button,
                    ],
                ),

                self.status_label,

                toga.Divider(),

                toga.Label(
                    "История и отчёт",
                    style=Pack(padding=(4, 0)),
                ),

                toga.Label("Дата начала периода"),
                self.history_start_input,

                toga.Label("Дата окончания периода"),
                self.history_end_input,

                toga.Box(
                    style=Pack(direction=ROW, padding=2),
                    children=[
                        apply_filter_button,
                        reset_filter_button,
                    ],
                ),

                self.history_label,
                export_button,
            ],
        )

        self.main_window = toga.MainWindow(
            title=self.formal_name
        )

        self.main_window.content = toga.ScrollContainer(
            content=content
        )

        self.main_window.show()

        self.refresh_active()

        # Автоматическое обновление каждую секунду
        self.timer_task = asyncio.create_task(
            self.update_timer()
        )

    # Таймер обновления
    async def update_timer(self):
        while True:
            await asyncio.sleep(1)
            self.refresh_active()

    # Ошибка
    def show_error(self, message: str):
        self.status_label.text = f"Ошибка: {message}"

        asyncio.create_task(
            self.main_window.dialog(
                toga.ErrorDialog("Ошибка", message)
            )
        )

    # Создание рейса
    def start_route(self, widget):
        try:
            route_number = self.route_number_input.value.strip()

            if not route_number:
                raise ValueError("Укажите номер рейса.")

            clients = int(self.clients_input.value)

            if clients <= 0:
                raise ValueError(
                    "Количество клиентов должно быть больше нуля."
                )

            self.route_service.start_route(
                route_number,
                clients,
                self.deadline_input.value,
            )

            self.status_label.text = "Рейс успешно начат."
            self.refresh_active()

        except ValueError as error:
            self.show_error(str(error))

        except Exception as error:
            self.show_error(
                f"Не удалось создать рейс: {error}"
            )

    # Обслуживание клиента
    def serve_client(self, widget):
        try:
            self.route_service.serve_one_client()

            self.status_label.text = (
                "Клиент отмечен как обслуженный."
            )

            self.refresh_active()

        except ValueError as error:
            self.show_error(str(error))

        except Exception as error:
            self.show_error(
                f"Не удалось обслужить клиента: {error}"
            )

    # Изменение конечного времени
    def change_deadline(self, widget):
        try:
            self.route_service.change_deadline(
                self.deadline_input.value
            )

            self.status_label.text = (
                "Конечное время обновлено."
            )

            self.refresh_active()

        except ValueError as error:
            self.show_error(str(error))

        except Exception as error:
            self.show_error(
                f"Не удалось изменить время: {error}"
            )

    # Закрытие рейса
    def close_route(self, widget):
        try:
            route = self.route_service.close_route()

            self.status_label.text = (
                "Рейс закрыт. Итоговое среднее время: "
                f"{format_duration(route.final_average_seconds or 0)}"
            )

            self.refresh_active()

        except ValueError as error:
            self.show_error(str(error))

        except Exception as error:
            self.show_error(
                f"Не удалось закрыть рейс: {error}"
            )

    # Обновление текущего рейса
    def refresh_active(self, widget=None):
        try:
            route = self.route_service.get_active_route()

            if route is None:
                self.route_number_value.text = "—"
                self.date_value.text = "—"
                self.clients_value.text = "—"
                self.deadline_value.text = "—"
                self.average_label.text = "—"

            else:
                now = datetime.now()
                remaining_clients = route.remaining_clients

                # РАСЧЁТ ДЛЯ ЭКРАНА:
                # (конец рейса - текущее время) / оставшиеся клиенты
                if remaining_clients <= 0:
                    average = 0
                else:
                    available_seconds = (
                        route.deadline - now
                    ).total_seconds()

                    average = round(
                        available_seconds / remaining_clients
                    )

                self.route_number_value.text = str(
                    route.route_number
                )

                self.date_value.text = (
                    route.started_at.strftime("%d.%m.%Y")
                )

                self.clients_value.text = (
                    f"{remaining_clients} из "
                    f"{route.initial_clients}"
                )

                self.deadline_value.text = (
                    route.deadline.strftime("%H:%M")
                )

                self.average_label.text = format_duration(
                    max(0, average)
                )

            self.refresh_history()

        except Exception as error:
            self.show_error(
                f"Не удалось обновить информацию: {error}"
            )

    # Фильтр истории
    def apply_history_filter(self, widget):
        try:
            start_text = self.history_start_input.value.strip()
            end_text = self.history_end_input.value.strip()

            if not start_text or not end_text:
                raise ValueError(
                    "Укажите обе даты: начала и окончания периода."
                )

            start_date = date.fromisoformat(start_text)
            end_date = date.fromisoformat(end_text)

            if start_date > end_date:
                raise ValueError(
                    "Начальная дата не может быть позже конечной."
                )

            self.history_filter_start = start_date
            self.history_filter_end = end_date

            self.refresh_history()

            self.status_label.text = (
                f"Фильтр применён: {start_date:%d.%m.%Y} — "
                f"{end_date:%d.%m.%Y}"
            )

        except ValueError as error:
            self.show_error(f"Ошибка фильтра: {error}")

        except Exception as error:
            self.show_error(
                f"Не удалось применить фильтр: {error}"
            )

    # Сброс фильтра
    def reset_history_filter(self, widget):
        self.history_start_input.value = ""
        self.history_end_input.value = ""

        self.history_filter_start = None
        self.history_filter_end = None

        self.refresh_history()

        self.status_label.text = "Фильтр сброшен."

    # История рейсов
    def refresh_history(self):
        try:
            if (
                self.history_filter_start is not None
                and self.history_filter_end is not None
            ):
                routes = self.repository.get_by_date_range(
                    self.history_filter_start,
                    self.history_filter_end,
                )

                closed_routes = [
                    route for route in routes if route.is_closed
                ]

            else:
                closed_routes = [
                    route
                    for route in self.repository.get_all()
                    if route.is_closed
                ][:5]

            if not closed_routes:
                self.history_label.text = (
                    "За выбранный период закрытых рейсов нет."
                    if self.history_filter_start is not None
                    else "Закрытых рейсов пока нет."
                )
                return

            lines = []

            for route in closed_routes:
                # Здесь отображается фактический результат,
                # рассчитанный при закрытии рейса.
                average = format_duration(
                    route.final_average_seconds or 0
                )

                lines.append(
                    f"{route.started_at:%d.%m.%Y} | "
                    f"Рейс {route.route_number} | {average}"
                )

            self.history_label.text = "\n".join(lines)

        except Exception as error:
            self.show_error(
                f"Не удалось загрузить историю: {error}"
            )

    # Экспорт CSV
    def export_report(self, widget):
        try:
            import sys

            if sys.platform == "android":
                self._export_android()
            else:
                self._export_desktop()

        except Exception as error:
            self.show_error(
                f"Не удалось экспортировать отчёт: {error}"
            )

    # Экспорт для ПК
    def _export_desktop(self):
        self.report_service.export_csv(
            self.export_temp_path
        )

        self.status_label.text = (
            f"Отчёт подготовлен: {self.export_temp_path}"
        )

        self.main_window.info_dialog(
            "Экспорт завершён",
            f"CSV-файл сохранён:\n{self.export_temp_path}",
        )

    # Экспорт для Android
    def _export_android(self):
        from android.content import Intent

        self.report_service.export_csv(
            self.export_temp_path
        )

        intent = Intent(Intent.ACTION_CREATE_DOCUMENT)
        intent.addCategory(Intent.CATEGORY_OPENABLE)
        intent.setType("text/csv")
        intent.putExtra(
            Intent.EXTRA_TITLE,
            "routes_report.csv",
        )

        self.status_label.text = (
            "Выберите папку для сохранения CSV."
        )

        self._impl.start_activity(
            intent,
            on_complete=self._on_export_result,
        )

    # Результат экспорта Android
    def _on_export_result(self, result_code, result_data):
        from android.app import Activity

        try:
            if (
                result_code != Activity.RESULT_OK
                or result_data is None
            ):
                self.status_label.text = "Экспорт отменён."
                return

            uri = result_data.getData()

            if uri is None:
                self.show_error(
                    "Android не вернул путь для сохранения."
                )
                return

            context = self._impl.native
            resolver = context.getContentResolver()

            output_stream = resolver.openOutputStream(uri)

            if output_stream is None:
                raise OSError(
                    "Не удалось открыть файл для записи."
                )

            try:
                csv_data = self.export_temp_path.read_bytes()
                output_stream.write(csv_data)
                output_stream.flush()
            finally:
                output_stream.close()

            self.status_label.text = (
                "CSV успешно сохранён: routes_report.csv"
            )

        except Exception as error:
            self.show_error(
                f"Ошибка сохранения CSV: {error}"
            )


def main():
    return RouteCalculatorApp(
        formal_name="Route Calculator",
        app_id="com.example.route_calculator",
    )
