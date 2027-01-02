from abc import ABC, abstractmethod
from datetime import datetime

from ddd_practice.model.events import DomainEvent


class EventBusProvider(ABC):
    @abstractmethod
    def emit_event(self, event: DomainEvent):
        raise NotImplementedError()

    @abstractmethod
    def get_events(self, from_datetime: datetime | None) -> list[DomainEvent]:
        raise NotImplementedError
