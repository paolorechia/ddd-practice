from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from ddd_practice.adapters.fixed_clock import FixedClock
from ddd_practice.adapters.in_memory_customer_repository import (
    InMemoryCustomerRepository,
)
from ddd_practice.adapters.in_memory_performance_repository import (
    InMemoryPerformanceRepository,
)
from ddd_practice.model.errors import InvalidSeatId, PerformanceHasAlreadyStarted
from ddd_practice.model.performance import Customer, Performance
from ddd_practice.ports.customer_repository import CustomerNotFound
from ddd_practice.ports.performance_repository import PerformanceNotFound
from ddd_practice.use_cases.create_customer import create_customer
from ddd_practice.use_cases.create_performance import create_performance
from ddd_practice.use_cases.hold_seat import hold_seat

NOW = datetime(year=2026, month=1, day=10, hour=10, minute=10, tzinfo=UTC)


@pytest.fixture
def fixed_clock() -> FixedClock:
    clock_current_time = NOW
    fixed_clock = FixedClock(clock_current_time)
    return fixed_clock


@pytest.fixture
def performance_repository() -> InMemoryPerformanceRepository:
    return InMemoryPerformanceRepository()


@pytest.fixture
def customer_repository() -> InMemoryCustomerRepository:
    return InMemoryCustomerRepository()


@pytest.fixture
def performance_beta(fixed_clock, performance_repository) -> Performance:
    performance_time = datetime(
        year=2026, month=3, day=16, hour=19, minute=30, tzinfo=UTC
    )
    return create_performance(
        clock=fixed_clock,
        performance_repository=performance_repository,
        performance_start_time=performance_time,
        number_of_seats=150,
        price_per_seat=Decimal("30.0"),
    )


@pytest.fixture
def customer_alice(customer_repository) -> Customer:
    return create_customer(customer_repository, "Alice")


def test_hold_seat(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
    customer_alice,
):
    hold = hold_seat(
        clock=fixed_clock,
        performance_repository=performance_repository,
        customer_repository=customer_repository,
        performance_id=performance_beta.id,
        customer_id=customer_alice.id,
        seat_id=0,
    )
    assert hold.seat_id == 0

    stored_p = performance_repository.get_performance(performance_beta.id)

    assert len(stored_p.active_holds(NOW)) == 1
    assert next(iter(stored_p.active_holds(NOW).values())) == hold


def test_hold_seat_invalid_customer_id(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
):
    with pytest.raises(CustomerNotFound):
        hold_seat(
            clock=fixed_clock,
            performance_repository=performance_repository,
            customer_repository=customer_repository,
            performance_id=performance_beta.id,
            customer_id=-1,  # type: ignore
            seat_id=0,
        )


def test_hold_seat_invalid_performance_id(
    fixed_clock,
    performance_repository,
    customer_repository,
    customer_alice,
):
    with pytest.raises(PerformanceNotFound):
        hold_seat(
            clock=fixed_clock,
            performance_repository=performance_repository,
            customer_repository=customer_repository,
            performance_id=-1,  # type: ignore
            customer_id=customer_alice.id,
            seat_id=0,
        )


def test_hold_invalid_seat_doesnt_update(
    fixed_clock,
    performance_repository,
    performance_beta,
    customer_repository,
    customer_alice,
):
    with pytest.raises(InvalidSeatId):
        hold_seat(
            clock=fixed_clock,
            performance_repository=performance_repository,
            customer_repository=customer_repository,
            performance_id=performance_beta.id,
            customer_id=customer_alice.id,
            seat_id=-1,
        )

    stored_p = performance_repository.get_performance(performance_beta.id)

    # Nothing is stored
    assert len(stored_p.active_holds(NOW)) == 0


def test_hold_performance_has_already_started_doesnt_update(
    performance_repository,
    performance_beta,
    customer_repository,
    customer_alice,
):
    with pytest.raises(PerformanceHasAlreadyStarted):
        hold_seat(
            clock=FixedClock(current=NOW + timedelta(days=365)),
            performance_repository=performance_repository,
            customer_repository=customer_repository,
            performance_id=performance_beta.id,
            customer_id=customer_alice.id,
            seat_id=0,
        )

    stored_p = performance_repository.get_performance(performance_beta.id)

    # Nothing is stored
    assert len(stored_p.active_holds(NOW)) == 0
