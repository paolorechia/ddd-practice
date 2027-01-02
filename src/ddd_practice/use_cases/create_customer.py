from uuid import uuid4

from ddd_practice.model.customer import Customer
from ddd_practice.model.events import CustomerCreated, DomainEvent
from ddd_practice.ports.clock import ClockProvider
from ddd_practice.ports.customer_repository import CustomerRepository
from ddd_practice.ports.event_bus_provider import EventBusProvider


def create_customer(
    clock_provider: ClockProvider,
    customer_repository: CustomerRepository,
    event_bus_provider: EventBusProvider,
    name: str,
) -> Customer:
    customer_id = uuid4()
    c = Customer(customer_id, name)
    customer_repository.save_customer(c)
    event_bus_provider.emit_event(
        DomainEvent(
            type_=CustomerCreated,
            payload=CustomerCreated(
                customer_id=c.id,
                name=c.name,
            ),
            emission_datetime=clock_provider.now(),
        )
    )
    return c
