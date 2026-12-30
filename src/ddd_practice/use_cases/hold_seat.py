from uuid import uuid4

from ddd_practice.model.performance import Customer, Hold, Performance, SeatId
from ddd_practice.ports.clock import ClockProvider
from ddd_practice.ports.customer_repository import CustomerRepository
from ddd_practice.ports.performance_repository import PerformanceRepository


def hold_seat(
    clock: ClockProvider,
    customer: Customer,
    performance: Performance,
    customer_repository: CustomerRepository,
    performance_repository: PerformanceRepository,
    seat_id: SeatId,
) -> Hold:
    hold_id = uuid4()
    now = clock.now()

    # Fetch entities from database
    c = customer_repository.get_customer(customer_id=customer.id)
    p = performance_repository.get_performance(performance_id=performance.id)

    # Apply model changes, which modifies p
    created_hold = p.hold(
        id_=hold_id,
        customer=c,
        seat_id=seat_id,
        now=now,
    )

    # Save and return
    performance_repository.save_performance(p)
    return created_hold
