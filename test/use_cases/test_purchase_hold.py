from datetime import UTC, datetime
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
from ddd_practice.model.errors import DuplicatePurchase
from ddd_practice.model.performance import Customer, Performance
from ddd_practice.ports.payment_provider import PaymentStatus, PaymentTransaction
from ddd_practice.ports.performance_repository import HoldNotFound, PerformanceNotFound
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
def customer_alice(customer_repository) -> Customer:
    return create_customer(customer_repository, "Alice")


def test_purchase_hold(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
    customer_alice,
    payment_provider,
):
    hold = hold_seat(
        clock=fixed_clock,
        performance_repository=performance_repository,
        customer_repository=customer_repository,
        performance_id=performance_beta.id,
        customer_id=customer_alice.id,
        seat_id=0,
    )
    purchase = purchase_hold(
        clock=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        hold_id=hold.id,
    )

    # Assert purchase generates successful payment transaction
    assert payment_provider.transactions[purchase.id] == PaymentTransaction(
        purchase_id=purchase.id,
        status=PaymentStatus.SUCCESS,
        amount=performance_beta.price_per_seat,
    )
    assert purchase.hold_id == hold.id

    # Assert purchase is stored
    p = performance_repository.get_performance(performance_id=performance_beta.id)
    saved_purchases = p.purchases
    assert len(saved_purchases) == 1
    sp = next(iter(saved_purchases.values()))
    assert sp == purchase


def test_purchase_hold_fails_correctly(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
    customer_alice,
    payment_provider,
):
    hold = hold_seat(
        clock=fixed_clock,
        performance_repository=performance_repository,
        customer_repository=customer_repository,
        performance_id=performance_beta.id,
        customer_id=customer_alice.id,
        seat_id=0,
    )

    payment_provider.should_fail = True
    purchase = purchase_hold(
        clock=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        hold_id=hold.id,
    )

    # Assert purchase generates failed payment transaction
    assert payment_provider.transactions[purchase.id] == PaymentTransaction(
        purchase_id=purchase.id,
        status=PaymentStatus.FAILURE,
        amount=performance_beta.price_per_seat,
    )
    assert purchase.hold_id == hold.id

    # Assert purchase is not stored
    p = performance_repository.get_performance(performance_id=performance_beta.id)
    saved_purchases = p.purchases
    assert len(saved_purchases) == 0


def test_duplicate_purchase_does_not_work(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
    customer_alice,
    payment_provider,
):
    hold = hold_seat(
        clock=fixed_clock,
        performance_repository=performance_repository,
        customer_repository=customer_repository,
        performance_id=performance_beta.id,
        customer_id=customer_alice.id,
        seat_id=0,
    )

    purchase_hold(
        clock=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        hold_id=hold.id,
    )

    with pytest.raises(DuplicatePurchase):
        purchase_hold(
            clock=fixed_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=performance_beta.id,
            hold_id=hold.id,
        )


def test_invalid_performance_id(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
    customer_alice,
    payment_provider,
):
    hold = hold_seat(
        clock=fixed_clock,
        performance_repository=performance_repository,
        customer_repository=customer_repository,
        performance_id=performance_beta.id,
        customer_id=customer_alice.id,
        seat_id=0,
    )

    with pytest.raises(PerformanceNotFound):
        purchase_hold(
            clock=fixed_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=-1,  # type: ignore
            hold_id=hold.id,
        )


def test_invalid_hold_id(
    fixed_clock,
    performance_repository,
    performance_beta,
    payment_provider,
):
    with pytest.raises(HoldNotFound):
        purchase_hold(
            clock=fixed_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=performance_beta.id,
            hold_id=-1,  # type: ignore
        )
