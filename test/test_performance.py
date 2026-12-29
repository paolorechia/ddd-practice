import pytest

from decimal import Decimal
from datetime import datetime, timedelta
from ddd_practice.performance import (
    Performance,
    Customer,
    SeatAlreadyTaken,
    InvalidSeatId,
    CustomerExceedsSeatLimit,
    DuplicatePurchase,
    HoldIsNotActive,
    SalesAreClosed,
    InvalidHoldId,
    PerformanceHasAlreadyStarted,
    CUSTOMER_SEAT_LIMIT,
    HOLD_EXPIRY_TIME_IN_MINUTES,
)


@pytest.fixture
def performance_zeus() -> Performance:
    five_days = datetime.now() + timedelta(days=5)
    performance = Performance.create(
        datetime_start=five_days,
        number_of_seats=60,
        price_per_seat=Decimal(50.0),
    )
    return performance


@pytest.fixture
def customer_john():
    return Customer.create("John")


@pytest.fixture
def customer_bob():
    return Customer.create("Bob")


def test_performance():
    now = datetime.now()
    performance = Performance.create(
        datetime_start=now,
        number_of_seats=5,
        price_per_seat=Decimal(50.0),
    )
    assert performance.price_per_seat == 50.0
    assert [p for p in performance.seats.keys()] == [0, 1, 2, 3, 4]
    assert performance.price_per_seat == 50.0


def test_hold(performance_zeus, customer_john, customer_bob):
    now = datetime.now()
    for i in range(CUSTOMER_SEAT_LIMIT):
        h = performance_zeus.create_hold(customer_john, i, now)
        assert h.id == i

    with pytest.raises(CustomerExceedsSeatLimit):
        performance_zeus.create_hold(customer_john, 10, now)

    with pytest.raises(SeatAlreadyTaken):
        performance_zeus.create_hold(customer_bob, 3, now)

    with pytest.raises(InvalidSeatId):
        performance_zeus.create_hold(customer_bob, -1, now)

    performance_zeus.create_hold(customer_bob, 10, now)

    john_holds = [
        h for h in performance_zeus.holds.values() if h.customer_id == customer_john.id
    ]
    bob_holds = [
        h for h in performance_zeus.holds.values() if h.customer_id == customer_bob.id
    ]
    assert len(john_holds) == CUSTOMER_SEAT_LIMIT
    assert len(bob_holds) == 1
    assert [h.seat_id for h in john_holds] == [0, 1, 2, 3, 4, 5]
    assert [h.seat_id for h in bob_holds] == [10]

    # Time travel for John's hold, earlier hold should expire
    performance_zeus.create_hold(
        customer_john, 0, datetime.now() + timedelta(minutes=11)
    )

    # Bob can also now take John's hold since it expired
    performance_zeus.create_hold(
        customer_bob, 1, datetime.now() + timedelta(minutes=11)
    )

    # Creating a hold once the show has started should not be possible
    with pytest.raises(PerformanceHasAlreadyStarted):
        performance_zeus.create_hold(
            customer_john, 0, datetime.now() + timedelta(days=5)
        )



def test_purchase(performance_zeus, customer_john, customer_bob):
    now = datetime.now()

    h0 = performance_zeus.create_hold(customer_john, 0, now)
    h1 = performance_zeus.create_hold(customer_john, 1, now)
    h2 = performance_zeus.create_hold(customer_john, 2, now)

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
    b0 = performance_zeus.create_hold(customer_bob, 1, now)

    with pytest.raises(HoldIsNotActive):
        performance_zeus.purchase(h1.id, now)

    with pytest.raises(HoldIsNotActive):
        performance_zeus.purchase(b0.id, now)


    # todo: test HoldIsRefunded, once refund is implemented
