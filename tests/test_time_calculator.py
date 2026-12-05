from datetime import datetime
from route_calculator.services.time_calculator import TimeCalculator


def test_average_seconds_per_client():
    now = datetime(2026, 12, 5, 23, 0)
    deadline = datetime(2026, 12, 6, 6, 0)
    assert TimeCalculator.average_seconds_per_client(deadline, 1, now) == 3600*7


def test_zero_clients_returns_zero():
    now = datetime(2026, 12, 5, 15, 0)
    deadline = datetime(2026, 12, 5, 18, 0)
    assert TimeCalculator.average_seconds_per_client(deadline, 0, now) == 0

test_average_seconds_per_client()