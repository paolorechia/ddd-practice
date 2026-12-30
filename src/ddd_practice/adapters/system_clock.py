from datetime import datetime

from ddd_practice.ports.clock import ClockProvider


class CustomSystemClock(ClockProvider):
    def now(self) -> datetime:
        return datetime.now()

    def to_py_datetime(
        self, year: int, month: int, day: int, hour: int, minute: int
    ) -> datetime:
        return datetime(year=year, month=month, day=day, hour=hour, minute=minute)
