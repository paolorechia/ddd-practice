from datetime import datetime

from ddd_practice.ports.clock import ClockProvider


class SystemClock(ClockProvider):
    def now(self) -> datetime:
        return datetime.now()
