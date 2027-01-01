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
    PerformanceNotFound,
)
from ddd_practice.model.errors import DuplicateRefund, InvalidPurchaseId
from ddd_practice.model.performance import Customer, Hold, Performance, Purchase
from ddd_practice.ports.payment_provider import TransactionStatus
from ddd_practice.ports.performance_repository import WriteError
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
def hold(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
    customer_alice,
) -> Hold:
    return hold_seat(
        clock=fixed_clock,
        performance_repository=performance_repository,
        customer_repository=customer_repository,
        performance_id=performance_beta.id,
        customer_id=customer_alice.id,
        seat_id=0,
    )


@pytest.fixture
def purchase(
    payment_provider, fixed_clock, performance_repository, performance_beta, hold
) -> Purchase:
    return purchase_hold(
        clock=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        hold_id=hold.id,
    )


@pytest.fixture
def customer_alice(customer_repository) -> Customer:
    return create_customer(customer_repository, "Alice")


def test_cancel_purchase(
    fixed_clock,
    performance_repository,
    purchase,
    performance_beta,
    payment_provider,
):
    refund = cancel_purchase(
        clock_provider=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        purchase_id=purchase.id,
    )

    p = performance_repository.get_performance(performance_beta.id)
    assert len(p.refunds) == 1
    stored_refund = next(iter(p.refunds.values()))
    assert refund == stored_refund
    assert stored_refund.purchase_id == purchase.id
    assert stored_refund.refunded_value == p.price_per_seat
    assert stored_refund.partial_refund_id is None


def test_cancel_purchase_twice_fails(
    fixed_clock, performance_repository, performance_beta, payment_provider, purchase
):
    cancel_purchase(
        clock_provider=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        purchase_id=purchase.id,
    )
    with pytest.raises(DuplicateRefund):
        cancel_purchase(
            clock_provider=fixed_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=performance_beta.id,
            purchase_id=purchase.id,
        )


def test_cancel_invalid_performance_id_fails(
    fixed_clock, performance_repository, payment_provider, purchase
):
    with pytest.raises(PerformanceNotFound):
        cancel_purchase(
            clock_provider=fixed_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=-1,  # type: ignore
            purchase_id=purchase.id,
        )


def test_cancel_invalid_purchase_id_fails(
    fixed_clock,
    performance_repository,
    payment_provider,
    performance_beta,
):
    with pytest.raises(InvalidPurchaseId):
        cancel_purchase(
            clock_provider=fixed_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=performance_beta.id,
            purchase_id=-1,  # type: ignore
        )


def test_cancel_purchase_fails_gracefully(
    fixed_clock,
    performance_repository,
    purchase,
    performance_beta,
    payment_provider,
):
    payment_provider.should_fail = True
    cancel_purchase(
        clock_provider=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        purchase_id=purchase.id,
    )

    p = performance_repository.get_performance(performance_beta.id)
    assert len(p.refunds) == 0


def test_cancel_purchase_failed_attempt_can_be_retried(
    fixed_clock,
    performance_repository,
    purchase,
    performance_beta,
    payment_provider,
):
    payment_provider.should_fail = True
    cancel_purchase(
        clock_provider=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        purchase_id=purchase.id,
    )
    p = performance_repository.get_performance(performance_beta.id)
    assert len(p.refunds) == 0

    payment_provider.should_fail = False
    cancel_purchase(
        clock_provider=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        purchase_id=purchase.id,
    )

    p = performance_repository.get_performance(performance_beta.id)
    assert len(p.refunds) == 1
    success_transactions = [
        tx
        for tx in payment_provider.refund_transactions[purchase.id]
        if tx.status == TransactionStatus.SUCCESS
    ]
    assert len(success_transactions) == 1


@pytest.mark.skip("Fix bug")
def test_cancel_purchase_handles_write_error(
    fixed_clock,
    performance_repository,
    purchase,
    performance_beta,
    payment_provider,
):
    performance_repository.fail_on_save = True
    with pytest.raises(WriteError):
        cancel_purchase(
            clock_provider=fixed_clock,
            payment_provider=payment_provider,
            performance_repository=performance_repository,
            performance_id=performance_beta.id,
            purchase_id=purchase.id,
        )
    performance_repository.fail_on_save = False
    cancel_purchase(
        clock_provider=fixed_clock,
        payment_provider=payment_provider,
        performance_repository=performance_repository,
        performance_id=performance_beta.id,
        purchase_id=purchase.id,
    )
    p = performance_repository.get_performance(performance_beta.id)
    assert len(p.refunds) == 1
    success_transactions = [
        tx
        for tx in payment_provider.refund_transactions[purchase.id]
        if tx.status == TransactionStatus.SUCCESS
    ]
    assert len(success_transactions) == 1
