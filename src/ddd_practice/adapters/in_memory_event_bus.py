from copy import deepcopy
from datetime import datetime

from ddd_practice.model.events import DomainEvent
from ddd_practice.ports.event_bus_provider import EventBusProvider


# TODO: this was incorrectly built on top of domain events
# Kept here to use in the future for outbound events
class InMemoryEventBus(EventBusProvider):
    def __init__(self):
        self._events: list[DomainEvent] = []

    def emit_event(self, event):
        self._events.append(event)

    def get_events(self, from_datetime: datetime | None) -> list[DomainEvent]:
        events = deepcopy(self._events)
        if from_datetime:
            events = [e for e in events if e.emission_datetime <= from_datetime]
        return events
