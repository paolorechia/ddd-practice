from datetime import UTC, datetime
from decimal import Decimal

import pytest

from ddd_practice.adapters.fake_payment_provider import FakePaymentProvider
from ddd_practice.adapters.fixed_clock import FixedClock
from ddd_practice.adapters.in_memory_customer_repository import (
    InMemoryCustomerRepository,
)
from ddd_practice.adapters.in_memory_event_bus import InMemoryEventBus
from ddd_practice.adapters.in_memory_performance_repository import (
    InMemoryPerformanceRepository,
)
from ddd_practice.adapters.uuid4_generator import UUID4Generator
from ddd_practice.model.customer import Customer
from ddd_practice.model.performance import Performance
from ddd_practice.use_cases.create_customer import create_customer
from ddd_practice.use_cases.create_performance import create_performance

NOW = datetime(year=2026, month=1, day=10, hour=10, minute=10, tzinfo=UTC)


@pytest.fixture
def fixed_clock() -> FixedClock:
    clock_current_time = NOW
    fixed_clock = FixedClock(clock_current_time)
    return fixed_clock


@pytest.fixture
def payment_provider() -> FakePaymentProvider:
    return FakePaymentProvider()


@pytest.fixture
def performance_repository() -> InMemoryPerformanceRepository:
    return InMemoryPerformanceRepository()


@pytest.fixture
def customer_repository() -> InMemoryCustomerRepository:
    return InMemoryCustomerRepository()


@pytest.fixture
def event_bus() -> InMemoryEventBus:
    return InMemoryEventBus()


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
def customer_alice(fixed_clock, customer_repository, event_bus) -> Customer:
    return create_customer(fixed_clock, customer_repository, event_bus, "Alice")


@pytest.fixture
def uuid_generator() -> UUID4Generator:
    return UUID4Generator()
