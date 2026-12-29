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
    CUSTOMER_SEAT_LIMIT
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
    for i in range(CUSTOMER_SEAT_LIMIT):
        h = performance_zeus.create_hold(customer_john, i)
        assert h.id == i

    with pytest.raises(CustomerExceedsSeatLimit):
        performance_zeus.create_hold(customer_john, 10)

    with pytest.raises(SeatAlreadyTaken):
        performance_zeus.create_hold(customer_bob, 3)

    with pytest.raises(InvalidSeatId):
        performance_zeus.create_hold(customer_bob, -1)

    performance_zeus.create_hold(customer_bob, 10)

    john_holds = [h for h in performance_zeus.holds.values() if h.customer_id == customer_john.id]
    bob_holds = [h for h in performance_zeus.holds.values() if h.customer_id == customer_bob.id]
    assert len(john_holds) == CUSTOMER_SEAT_LIMIT
    assert len(bob_holds) == 1
    assert [h.seat_id for h in john_holds] == [0, 1, 2, 3, 4, 5]
    assert [h.seat_id for h in bob_holds] == [10]

    # Time travel for John's hold, it should expire
    john_holds[0].expiry_time = datetime.now() - timedelta(minutes=11)

    # John can now create another hold
    performance_zeus.create_hold(customer_john, 0)

def test_purchase(performance_zeus, customer_john):
    h0 = performance_zeus.create_hold(customer_john, 0)
    h1 = performance_zeus.create_hold(customer_john, 1)
    h2 = performance_zeus.create_hold(customer_john, 2)

    p = performance_zeus.purchase(h0.id)
    assert p.is_paid

    with pytest.raises(DuplicatePurchase):
        performance_zeus.purchase(h0.id)

    with pytest.raises(InvalidHoldId):
        performance_zeus.purchase(-1)

    h1.expiry_time = datetime.now() - timedelta(minutes=11)
    with pytest.raises(HoldIsNotActive):
        performance_zeus.purchase(h1.id)


    # Time travel, pretend show has started
    performance_zeus.datetime_start = datetime.now()

    # Sales should be blocked
    with pytest.raises(SalesAreClosed):
        performance_zeus.purchase(h2.id)

    # Give 1 second back, purchase should now work
    performance_zeus.datetime_start = datetime.now() + timedelta(seconds=1)
    performance_zeus.purchase(h2.id)

    # todo: test HoldIsRefunded, once refund is implemented