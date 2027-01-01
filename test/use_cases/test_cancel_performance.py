from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from ddd_practice.adapters.fake_payment_provider import FakePaymentProvider
from ddd_practice.adapters.fixed_clock import FixedClock
from ddd_practice.adapters.in_memory_customer_repository import (
    InMemoryCustomerRepository,
)
from ddd_practice.adapters.in_memory_performance_repository import (
    InMemoryPerformanceRepository,
)
from ddd_practice.adapters.uuid4_generator import UUID4Generator
from ddd_practice.model.errors import PerformanceIsCancelled
from ddd_practice.model.performance import Performance
from ddd_practice.ports.performance_repository import PerformanceNotFound
from ddd_practice.use_cases.cancel_performance import cancel_performance
from ddd_practice.use_cases.cancel_purchase import cancel_purchase
from ddd_practice.use_cases.create_customer import create_customer
from ddd_practice.use_cases.create_performance import create_performance
from ddd_practice.use_cases.hold_seat import hold_seat
from ddd_practice.use_cases.purchase_hold import purchase_hold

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
def uuid_generator() -> UUID4Generator:
    return UUID4Generator()


def test_cancel_performance(
    fixed_clock,
    performance_repository,
    performance_beta,
    uuid_generator,
    payment_provider,
):
    cancel_performance(
        clock_provider=fixed_clock,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        uuid_generator=uuid_generator,
        payment_provider=payment_provider,
    )
    p = performance_repository.get_performance(performance_beta.id)
    assert p.is_cancelled


def test_cancel_performance_invalid_id(
    fixed_clock,
    performance_repository,
    uuid_generator,
    payment_provider,
):
    with pytest.raises(PerformanceNotFound):
        cancel_performance(
            clock_provider=fixed_clock,
            performance_repository=performance_repository,
            performance_id=-1,  # type: ignore
            uuid_generator=uuid_generator,
            payment_provider=payment_provider,
        )


def test_cancel_performance_blocks_new_holds(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
    uuid_generator,
    payment_provider,
):
    cancel_performance(
        clock_provider=fixed_clock,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        uuid_generator=uuid_generator,
        payment_provider=payment_provider,
    )
    customer_alice = create_customer(customer_repository, "Alice")

    with pytest.raises(PerformanceIsCancelled):
        hold_seat(
            fixed_clock,
            customer_alice.id,
            performance_beta.id,
            customer_repository,
            performance_repository,
            0,
        )


def test_cancel_performance_blocks_purchases(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
    uuid_generator,
    payment_provider,
):
    customer_alice = create_customer(customer_repository, "Alice")

    ha = hold_seat(
        fixed_clock,
        customer_alice.id,
        performance_beta.id,
        customer_repository,
        performance_repository,
        0,
    )

    cancel_performance(
        clock_provider=fixed_clock,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        uuid_generator=uuid_generator,
        payment_provider=payment_provider,
    )

    with pytest.raises(PerformanceIsCancelled):
        purchase_hold(
            clock=fixed_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=performance_beta.id,
            hold_id=ha.id,  # type: ignore
        )


def test_cancel_performance_blocks_refunds(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
    uuid_generator,
    payment_provider,
):
    customer_alice = create_customer(customer_repository, "Alice")

    ha = hold_seat(
        fixed_clock,
        customer_alice.id,
        performance_beta.id,
        customer_repository,
        performance_repository,
        0,
    )

    pa = purchase_hold(
        clock=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        hold_id=ha.id,  # type: ignore
    )
    cancel_performance(
        clock_provider=fixed_clock,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        uuid_generator=uuid_generator,
        payment_provider=payment_provider,
    )

    with pytest.raises(PerformanceIsCancelled):
        cancel_purchase(
            clock_provider=fixed_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=performance_beta.id,
            purchase_id=pa.id,
        )


@pytest.mark.parametrize("timedelta_days", [10, 30, 90, 120])
def test_cancel_performance_refunds_purchases_in_full(
    fixed_clock,
    customer_repository,
    performance_repository,
    performance_beta,
    payment_provider,
    uuid_generator,
    timedelta_days,
):
    customer_alice = create_customer(customer_repository, "Alice")
    hold_alice = hold_seat(
        clock=fixed_clock,
        performance_repository=performance_repository,
        customer_repository=customer_repository,
        performance_id=performance_beta.id,
        customer_id=customer_alice.id,
        seat_id=0,
    )
    hold_alice2 = hold_seat(
        clock=fixed_clock,
        performance_repository=performance_repository,
        customer_repository=customer_repository,
        performance_id=performance_beta.id,
        customer_id=customer_alice.id,
        seat_id=1,
    )
    purchase_hold(
        clock=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        hold_id=hold_alice.id,  # type: ignore
    )
    purchase_hold(
        clock=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        hold_id=hold_alice2.id,  # type: ignore
    )
    clock = FixedClock(fixed_clock.now() + timedelta(days=timedelta_days))
    cancel_performance(
        clock_provider=clock,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        uuid_generator=uuid_generator,
        payment_provider=payment_provider,
    )

    assert len(payment_provider.cancellation_refund_transactions) == 2
    assert (
        sum(
            tx.amount
            for tx in payment_provider.cancellation_refund_transactions.values()
        )
        == performance_beta.price_per_seat * 2
    )
