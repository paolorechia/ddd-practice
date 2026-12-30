from abc import abstractmethod
from datetime import datetime


class ClockProvider:
    @abstractmethod
    def now(self) -> datetime:
        raise NotImplementedError
