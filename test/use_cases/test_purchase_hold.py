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
from ddd_practice.model.errors import DuplicatePurchase, HoldIsNotActive, InvalidHoldId
from ddd_practice.model.performance import Customer, Performance
from ddd_practice.ports.payment_provider import PaymentStatus, PaymentTransaction
from ddd_practice.ports.performance_repository import (
    PerformanceNotFound,
    WriteError,
)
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
    purchase, _ = purchase_hold(
        clock=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        hold_id=hold.id,
    )
    assert purchase is not None
    # Assert purchase generates successful payment transaction
    assert payment_provider.transactions[hold.id] == PaymentTransaction(
        hold_id=hold.id,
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


def test_purchase_expired_hold_fails(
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
    purchase_clock = FixedClock(
        current=fixed_clock.now() + timedelta(minutes=10, seconds=1)
    )
    with pytest.raises(HoldIsNotActive):
        purchase_hold(
            clock=purchase_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=performance_beta.id,
            hold_id=hold.id,
        )


def test_purchase_hold_handles_payment_provider_failure_gracefully(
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
    _, transaction1 = purchase_hold(
        clock=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        hold_id=hold.id,
    )
    saved_purchases = performance_repository.get_performance(
        performance_id=performance_beta.id
    ).purchases

    assert len(saved_purchases) == 0
    assert len(payment_provider.get_transactions()) == 1

    # Assert purchase generates failed payment transaction
    assert transaction1 == PaymentTransaction(
        hold_id=transaction1.hold_id,
        status=PaymentStatus.FAILURE,
        amount=performance_beta.price_per_seat,
    )
    # Assert purchase is stored (but can be reprocessed)
    p = performance_repository.get_performance(performance_id=performance_beta.id)
    saved_purchases = p.purchases

    # Second payment attempt should now work and end state is consistent
    payment_provider.should_fail = False
    _, transaction2 = purchase_hold(
        clock=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        hold_id=hold.id,
    )
    assert transaction2 == PaymentTransaction(
        hold_id=transaction2.hold_id,
        status=PaymentStatus.SUCCESS,
        amount=performance_beta.price_per_seat,
    )
    saved_purchases = performance_repository.get_performance(
        performance_id=performance_beta.id
    ).purchases
    assert len(saved_purchases) == 1
    assert len(payment_provider.get_transactions()) == 1


def test_duplicate_purchase_fails(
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

    # Only one purchase is stored
    p = performance_repository.get_performance(performance_id=performance_beta.id)
    saved_purchases = p.purchases
    assert len(saved_purchases) == 1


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
    with pytest.raises(InvalidHoldId):
        purchase_hold(
            clock=fixed_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=performance_beta.id,
            hold_id=-1,  # type: ignore
        )


def test_purchase_hold_handles_write_error_gracefully(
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
    performance_repository.fail_on_save = True
    with pytest.raises(WriteError):
        purchase_hold(
            clock=fixed_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=performance_beta.id,
            hold_id=hold.id,
        )
    p = performance_repository.get_performance(performance_id=performance_beta.id)
    saved_purchases = p.purchases
    assert len(saved_purchases) == 0

    # Purchase should now work
    performance_repository.fail_on_save = False
    second_p, _ = purchase_hold(
        clock=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        hold_id=hold.id,
    )
    # Assert purchase generates successful payment transaction
    assert payment_provider.transactions[hold.id] == PaymentTransaction(
        hold_id=hold.id,
        status=PaymentStatus.SUCCESS,
        amount=performance_beta.price_per_seat,
    )
    assert second_p is not None
    assert second_p.hold_id == hold.id

    # Assert purchase is stored
    p = performance_repository.get_performance(performance_id=performance_beta.id)
    saved_purchases = p.purchases
    assert len(saved_purchases) == 1
    sp = next(iter(saved_purchases.values()))
    assert sp == second_p
    assert len(payment_provider.get_transactions()) == 1
