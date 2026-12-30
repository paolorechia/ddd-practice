from abc import abstractmethod
from datetime import datetime


class ClockProvider:
    @abstractmethod
    def now(self) -> datetime:
        raise NotImplementedError

    def to_py_datetime(
        self, year: int, month: int, day: int, hour: int, minute: int
    ) -> datetime:
        raise NotImplementedError
