from dataclasses import dataclass
from datetime import datetime


@dataclass
class Route:
    id: int | None
    route_number: str
    started_at: datetime
    deadline: datetime
    initial_clients: int
    remaining_clients: int
    closed_at: datetime | None = None
    final_average_seconds: int | None = None

    @property
    def is_closed(self) -> bool:
        return self.closed_at is not None
