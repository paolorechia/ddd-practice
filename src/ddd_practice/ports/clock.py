from abc import abstractmethod
from datetime import datetime
from typing import Protocol


class ClockProvider(Protocol):
    @abstractmethod
    def now(self) -> datetime:
        raise NotImplementedError
    
    @abstractmethod
    def wow(self):
        raise NotImplementedError