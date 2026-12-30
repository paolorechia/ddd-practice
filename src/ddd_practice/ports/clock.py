from abc import ABC, abstractmethod
from datetime import datetime


class ClockProvider(ABC):
    @abstractmethod
    def now(self) -> datetime:
        raise NotImplementedError
