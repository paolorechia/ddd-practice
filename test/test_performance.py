from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from ddd_practice.performance import (
    CUSTOMER_SEAT_LIMIT,
    HOLD_EXPIRY_TIME_IN_MINUTES,
    Customer,
    CustomerExceedsSeatLimit,
    DuplicatePurchase,
    HoldIsNotActive,
    InvalidHoldId,
    InvalidSeatId,
    Performance,
    PerformanceHasAlreadyStarted,
    SalesAreClosed,
    SeatAlreadyTaken,
)


@pytest.fixture
def performance_zeus() -> Performance:
    five_days = datetime.now() + timedelta(days=5)
    performance = Performance.create(
        datetime_start=five_days,
        number_of_seats=60,
        price_per_seat=Decimal("50.0"),
    )
    return performance


@pytest.fixture
def customer_john():
    return Customer(uuid4(), "John")


@pytest.fixture
def customer_bob():
    return Customer(uuid4(), "Bob")


def test_performance():
    now = datetime.now()
    performance = Performance.create(
        datetime_start=now,
        number_of_seats=5,
        price_per_seat=Decimal("50.0"),
    )
    assert performance._price_per_seat == 50.0
    assert [p for p in performance._seats] == [0, 1, 2, 3, 4]
    assert performance._price_per_seat == 50.0


def test_hold_customer_seat_limit_holds(performance_zeus, customer_john):
    now = datetime.now()
    for i in range(CUSTOMER_SEAT_LIMIT):
        performance_zeus.hold(uuid4(), customer_john, i, now)

    with pytest.raises(CustomerExceedsSeatLimit):
        performance_zeus.hold(uuid4(), customer_john, 10, now)

    john_holds = performance_zeus.holds_for(customer_john.id, now)
    assert [h.seat_id for h in john_holds] == [0, 1, 2, 3, 4, 5]


def test_hold_cant_be_taken(performance_zeus, customer_john, customer_bob):
    now = datetime.now()
    performance_zeus.hold(uuid4(), customer_bob, 0, now)

    with pytest.raises(SeatAlreadyTaken):
        performance_zeus.hold(uuid4(), customer_john, 0, now)


def test_hold_expires(performance_zeus, customer_bob):
    now = datetime.now()
    h = performance_zeus.hold(uuid4(), customer_bob, 0, now)
    assert h.is_active(now)
    assert not h.is_active(
        now + timedelta(minutes=HOLD_EXPIRY_TIME_IN_MINUTES, microseconds=1)
    )


def test_hold_invalid_seat(performance_zeus, customer_bob):
    with pytest.raises(InvalidSeatId):
        performance_zeus.hold(uuid4(), customer_bob, -1, datetime.now())


def test_expired_hold_doesnt_block(performance_zeus, customer_john, customer_bob):
    now = datetime.now()
    performance_zeus.hold(uuid4(), customer_bob, 0, now)
    performance_zeus.hold(
        uuid4(),
        customer_john,
        0,
        now + timedelta(minutes=HOLD_EXPIRY_TIME_IN_MINUTES, microseconds=1),
    )


def test_hold_doesnt_work_once_show_starts(performance_zeus, customer_john):
    with pytest.raises(PerformanceHasAlreadyStarted):
        performance_zeus.hold(
            uuid4(), customer_john, 0, datetime.now() + timedelta(days=5)
        )


def test_purchase_works(performance_zeus, customer_john):
    now = datetime.now()
    h0 = performance_zeus.hold(uuid4(), customer_john, 0, now)
    p = performance_zeus.purchase(h0.id, now)
    assert p.is_paid


def test_duplicate_purchase_is_blocked(performance_zeus, customer_john):
    now = datetime.now()
    h0 = performance_zeus.hold(uuid4(), customer_john, 0, now)
    performance_zeus.purchase(h0.id, now)
    with pytest.raises(DuplicatePurchase):
        performance_zeus.purchase(h0.id, now)


def test_purchase_invalid_hold_id(performance_zeus):
    now = datetime.now()
    with pytest.raises(InvalidHoldId):
        performance_zeus.purchase(-1, now)


def test_purchase_doesnt_work_expired_hold(performance_zeus, customer_john):
    now = datetime.now()
    h1 = performance_zeus.hold(uuid4(), customer_john, 0, now)
    with pytest.raises(HoldIsNotActive):
        performance_zeus.purchase(
            h1.id, now + timedelta(minutes=HOLD_EXPIRY_TIME_IN_MINUTES, seconds=1)
        )


def test_sales_should_be_blocked_if_show_has_started(performance_zeus, customer_john):
    # Sales should be blocked in the future
    now = datetime.now()
    h2 = performance_zeus.hold(uuid4(), customer_john, 0, now)
    with pytest.raises(SalesAreClosed):
        performance_zeus.purchase(h2.id, now + timedelta(days=5))


# todo: test HoldIsRefunded, once refund is implemented


def test_purchase(performance_zeus, customer_john, customer_bob):
    now = datetime.now()

    h0 = performance_zeus.hold(uuid4(), customer_john, 0, now)
    h1 = performance_zeus.hold(uuid4(), customer_john, 1, now)
    h2 = performance_zeus.hold(uuid4(), customer_john, 2, now)

    p = performance_zeus.purchase(h0.id, now)
    assert p.is_paid

    with pytest.raises(DuplicatePurchase):
        performance_zeus.purchase(h0.id, now)

    with pytest.raises(InvalidHoldId):
        performance_zeus.purchase(-1, now)

    with pytest.raises(HoldIsNotActive):
        performance_zeus.purchase(
            h1.id, now + timedelta(minutes=HOLD_EXPIRY_TIME_IN_MINUTES, seconds=1)
        )

    # Sales should be blocked in the future
    with pytest.raises(SalesAreClosed):
        performance_zeus.purchase(h2.id, now + timedelta(days=5))

    # All holds should now have expired
    now = datetime.now() + timedelta(minutes=HOLD_EXPIRY_TIME_IN_MINUTES, seconds=1)

    # Bob should be able to hold the seat that was freed
    performance_zeus.hold(uuid4(), customer_bob, 1, now)

    # John should no longer be able to purchase it
    with pytest.raises(HoldIsNotActive):
        performance_zeus.purchase(h1.id, now)

    # todo: test HoldIsRefunded, once refund is implemented
