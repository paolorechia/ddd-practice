from datetime import datetime

from ddd_practice.ports.clock import ClockProvider


class FixedClock(ClockProvider):
    def __init__(self, current: datetime):
        self.current = current

    def now(self) -> datetime:
        return self.current
