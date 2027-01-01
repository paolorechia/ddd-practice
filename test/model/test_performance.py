from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from ddd_practice.model.performance import (
    CUSTOMER_SEAT_LIMIT,
    CannotCreatePerformanceInPast,
    Customer,
    CustomerExceedsSeatLimit,
    DuplicatePurchase,
    DuplicateRefund,
    HoldIsNotActive,
    InvalidHoldId,
    InvalidPurchaseId,
    InvalidRefundIdList,
    InvalidSeatId,
    Performance,
    PerformanceHasAlreadyStarted,
    PerformanceIsCancelled,
    RefundId,
    SeatAlreadyTaken,
)

NOW = datetime(2027, 3, 1, 12, 0)


@pytest.fixture
def performance_zeus() -> Performance:
    five_days = NOW + timedelta(days=5)
    performance = Performance.create(
        performance_id=uuid4(),
        datetime_start=five_days,
        number_of_seats=60,
        price_per_seat=Decimal("50.0"),
        now=NOW,
    )
    return performance


@pytest.fixture
def customer_john():
    return Customer(uuid4(), "John")


@pytest.fixture
def customer_bob():
    return Customer(uuid4(), "Bob")


def test_performance():
    performance = Performance.create(
        performance_id=uuid4(),
        datetime_start=NOW + timedelta(days=5),
        number_of_seats=5,
        price_per_seat=Decimal("50.0"),
        now=NOW,
    )
    assert performance.price_per_seat == 50.0
    assert [p for p in performance.seats] == [0, 1, 2, 3, 4]
    assert performance.price_per_seat == 50.0


def test_create_performance_in_past_fails():
    with pytest.raises(CannotCreatePerformanceInPast):
        Performance.create(
            performance_id=uuid4(),
            datetime_start=NOW,
            number_of_seats=5,
            price_per_seat=Decimal("50.0"),
            now=NOW,
        )


def test_hold_customer_seat_limit_holds(performance_zeus, customer_john):
    for i in range(CUSTOMER_SEAT_LIMIT):
        performance_zeus.hold(uuid4(), customer_john, i, NOW)

    with pytest.raises(CustomerExceedsSeatLimit):
        performance_zeus.hold(uuid4(), customer_john, 10, NOW)

    john_holds = performance_zeus.holds_for(customer_john.id, NOW)
    assert [h.seat_id for h in john_holds] == [0, 1, 2, 3, 4, 5]


def test_hold_cant_be_taken(performance_zeus, customer_john, customer_bob):
    performance_zeus.hold(uuid4(), customer_bob, 0, NOW)

    with pytest.raises(SeatAlreadyTaken):
        performance_zeus.hold(uuid4(), customer_john, 0, NOW)


def test_hold_expires(performance_zeus, customer_bob):
    h = performance_zeus.hold(uuid4(), customer_bob, 0, NOW)
    assert h.is_active(NOW)
    assert not h.is_active(NOW + timedelta(minutes=10, microseconds=1))


def test_hold_invalid_seat(performance_zeus, customer_bob):
    with pytest.raises(InvalidSeatId):
        performance_zeus.hold(uuid4(), customer_bob, -1, datetime.now())


def test_expired_hold_doesnt_block(performance_zeus, customer_john, customer_bob):
    performance_zeus.hold(uuid4(), customer_bob, 0, NOW)
    performance_zeus.hold(
        uuid4(),
        customer_john,
        0,
        NOW + timedelta(minutes=10, microseconds=1),
    )


def test_hold_doesnt_work_once_show_starts(performance_zeus, customer_john):
    with pytest.raises(PerformanceHasAlreadyStarted):
        performance_zeus.hold(uuid4(), customer_john, 0, NOW + timedelta(days=5))


def test_hold_works_right_before_show_starts(performance_zeus, customer_john):
    performance_zeus.hold(
        uuid4(), customer_john, 0, NOW + timedelta(days=4, hours=23, minutes=59)
    )


def test_purchase_works(performance_zeus, customer_john):
    h0 = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    p = performance_zeus.purchase(uuid4(), h0.id, NOW)
    assert p.customer_id == h0.customer_id


def test_duplicate_purchase_is_blocked(performance_zeus, customer_john):
    h0 = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    performance_zeus.purchase(uuid4(), h0.id, NOW)
    with pytest.raises(DuplicatePurchase):
        performance_zeus.purchase(uuid4(), h0.id, NOW)


def test_duplicate_purchase_id_is_blocked(performance_zeus, customer_john):
    h0 = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    h1 = performance_zeus.hold(uuid4(), customer_john, 1, NOW)

    id = uuid4()
    performance_zeus.purchase(id, h0.id, NOW)

    with pytest.raises(DuplicatePurchase):
        performance_zeus.purchase(id, h1.id, NOW)


def test_purchase_invalid_hold_id(performance_zeus):
    with pytest.raises(InvalidHoldId):
        performance_zeus.purchase(uuid4(), -1, NOW)


def test_purchase_close_to_expiry_works(performance_zeus, customer_john):
    h1 = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    performance_zeus.purchase(uuid4(), h1.id, NOW + timedelta(minutes=9, seconds=59))


def test_purchase_doesnt_work_expired_hold(performance_zeus, customer_john):
    h1 = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    with pytest.raises(HoldIsNotActive):
        performance_zeus.purchase(uuid4(), h1.id, NOW + timedelta(minutes=10))


def test_purchase_blocks_hold(performance_zeus, customer_john):
    h1 = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    performance_zeus.purchase(uuid4(), h1.id, NOW)

    with pytest.raises(SeatAlreadyTaken):
        performance_zeus.hold(
            uuid4(), customer_john, 0, NOW + timedelta(minutes=10, microseconds=1)
        )


def test_hold_limits_take_into_account_purchases(performance_zeus, customer_john):
    for i in range(CUSTOMER_SEAT_LIMIT):
        h = performance_zeus.hold(uuid4(), customer_john, i, NOW)
        performance_zeus.purchase(uuid4(), h.id, NOW)

    with pytest.raises(CustomerExceedsSeatLimit):
        performance_zeus.hold(
            uuid4(), customer_john, 10, NOW + timedelta(minutes=10, microseconds=1)
        )


def test_sales_should_be_blocked_if_show_has_started(performance_zeus, customer_john):
    # Sales should be blocked in the future
    h2 = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    with pytest.raises(PerformanceHasAlreadyStarted):
        performance_zeus.purchase(uuid4(), h2.id, NOW + timedelta(days=5))


def test_refund_100_pct_lower_bound(performance_zeus, customer_john):
    h = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    p = performance_zeus.purchase(uuid4(), h.id, NOW)
    r = performance_zeus.cancel_purchase(uuid4(), p.id, NOW)
    assert r.refunded_value == performance_zeus.price_per_seat


def test_refund_100_pct_upper_bound(performance_zeus, customer_john):
    h = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    p = performance_zeus.purchase(uuid4(), h.id, NOW)
    r = performance_zeus.cancel_purchase(uuid4(), p.id, NOW + timedelta(days=3))
    assert r.refunded_value == performance_zeus.price_per_seat


def test_refund_50_pct_lower_bound(performance_zeus, customer_john):
    h = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    p = performance_zeus.purchase(uuid4(), h.id, NOW)
    r = performance_zeus.cancel_purchase(
        uuid4(), p.id, NOW + timedelta(days=3, seconds=1)
    )
    assert r.refunded_value == performance_zeus.price_per_seat * Decimal("0.5")


def test_refund_50_pct_upper_bound(performance_zeus, customer_john):
    h = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    p = performance_zeus.purchase(uuid4(), h.id, NOW)
    r = performance_zeus.cancel_purchase(
        uuid4(), p.id, NOW + timedelta(days=4, hours=22)
    )
    assert r.refunded_value == performance_zeus.price_per_seat * Decimal("0.5")


def test_refund_0_pct_lower_bound(performance_zeus, customer_john):
    h = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    p = performance_zeus.purchase(uuid4(), h.id, NOW)
    r = performance_zeus.cancel_purchase(
        uuid4(), p.id, NOW + timedelta(days=4, hours=22, seconds=1)
    )
    assert r.refunded_value == 0


def test_refund_0_pct_upper_bound(performance_zeus, customer_john):
    h = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    p = performance_zeus.purchase(uuid4(), h.id, NOW)
    r = performance_zeus.cancel_purchase(
        uuid4(), p.id, NOW + timedelta(days=4, hours=23, minutes=59, seconds=59)
    )
    assert r.refunded_value == 0


def test_refund_has_already_started(performance_zeus, customer_john):
    h = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    p = performance_zeus.purchase(uuid4(), h.id, NOW)
    with pytest.raises(PerformanceHasAlreadyStarted):
        performance_zeus.cancel_purchase(uuid4(), p.id, NOW + timedelta(days=5))


def test_refund_invalid_purchase_id(performance_zeus):
    with pytest.raises(InvalidPurchaseId):
        performance_zeus.cancel_purchase(uuid4(), -1, NOW)


def test_refunded_seat_can_be_held_again(performance_zeus, customer_john):
    h = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    p = performance_zeus.purchase(uuid4(), h.id, NOW)
    performance_zeus.cancel_purchase(uuid4(), p.id, NOW)
    performance_zeus.hold(uuid4(), customer_john, 0, NOW)


def test_refund_cannot_be_done_twice(performance_zeus, customer_john):
    h = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    p = performance_zeus.purchase(uuid4(), h.id, NOW)
    performance_zeus.cancel_purchase(uuid4(), p.id, NOW)
    with pytest.raises(DuplicateRefund):
        performance_zeus.cancel_purchase(uuid4(), p.id, NOW)


def test_refund_id_cannot_be_reused(performance_zeus, customer_john):
    h = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    h2 = performance_zeus.hold(uuid4(), customer_john, 1, NOW)
    id = uuid4()
    p = performance_zeus.purchase(uuid4(), h.id, NOW)
    p2 = performance_zeus.purchase(uuid4(), h2.id, NOW)

    performance_zeus.cancel_purchase(id, p.id, NOW)
    with pytest.raises(DuplicateRefund):
        performance_zeus.cancel_purchase(id, p2.id, NOW)


def test_performance_cancel(performance_zeus, customer_john, customer_bob):
    performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    h1 = performance_zeus.hold(uuid4(), customer_john, 1, NOW)
    h2 = performance_zeus.hold(uuid4(), customer_bob, 2, NOW)
    performance_zeus.purchase(uuid4(), h1.id, NOW)
    performance_zeus.purchase(uuid4(), h2.id, NOW)

    refund_ids = [uuid4(), uuid4()]
    refunds = performance_zeus.cancel(refund_ids, NOW)
    assert performance_zeus.is_cancelled
    assert len(performance_zeus.active_holds(NOW)) == 0
    assert len(performance_zeus.active_purchases()) == 0

    assert len(refunds) == 2


def test_performance_cancel_fails_with_id_list_empty(
    performance_zeus, customer_john, customer_bob
):
    performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    h1 = performance_zeus.hold(uuid4(), customer_john, 1, NOW)
    h2 = performance_zeus.hold(uuid4(), customer_bob, 2, NOW)
    performance_zeus.purchase(uuid4(), h1.id, NOW)
    performance_zeus.purchase(uuid4(), h2.id, NOW)

    refund_ids: list[RefundId] = []
    with pytest.raises(InvalidRefundIdList):
        performance_zeus.cancel(refund_ids, NOW)


def test_performance_cancel_blocks_hold(performance_zeus, customer_john):
    performance_zeus.cancel([], NOW)
    with pytest.raises(PerformanceIsCancelled):
        performance_zeus.hold(uuid4(), customer_john, 0, NOW)


def test_performance_cancel_blocks_purchase(performance_zeus, customer_john):
    h0 = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    performance_zeus.cancel([], NOW)
    with pytest.raises(PerformanceIsCancelled):
        performance_zeus.purchase(uuid4(), h0.id, NOW)


def test_performance_cancel_blocks_refund(performance_zeus, customer_john):
    h0 = performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    p0 = performance_zeus.purchase(uuid4(), h0.id, NOW)
    performance_zeus.cancel([uuid4()], NOW)

    with pytest.raises(PerformanceIsCancelled):
        performance_zeus.cancel_purchase(uuid4(), p0.id, NOW)


def test_cannot_cancel_twice(performance_zeus):
    performance_zeus.cancel([], NOW)
    with pytest.raises(PerformanceIsCancelled):
        performance_zeus.cancel([], NOW)


def test_performance_cancel_full_refund(performance_zeus, customer_john, customer_bob):
    performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    h1 = performance_zeus.hold(uuid4(), customer_john, 1, NOW)
    h2 = performance_zeus.hold(uuid4(), customer_bob, 2, NOW)
    performance_zeus.purchase(uuid4(), h1.id, NOW)
    performance_zeus.purchase(uuid4(), h2.id, NOW)

    refund_ids = [uuid4(), uuid4()]
    refunds = performance_zeus.cancel(
        refund_ids, NOW + timedelta(days=4, hours=23, minutes=59)
    )
    assert performance_zeus.is_cancelled
    assert len(performance_zeus.active_holds(NOW)) == 0
    assert len(performance_zeus.active_purchases()) == 0

    assert len(refunds) == 2
    assert refunds[0].refunded_value == performance_zeus.price_per_seat
    assert refunds[1].refunded_value == performance_zeus.price_per_seat


def test_performance_cancel_works_even_after_start(
    performance_zeus, customer_john, customer_bob
):
    performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    h1 = performance_zeus.hold(uuid4(), customer_john, 1, NOW)
    h2 = performance_zeus.hold(uuid4(), customer_bob, 2, NOW)
    performance_zeus.purchase(uuid4(), h1.id, NOW)
    performance_zeus.purchase(uuid4(), h2.id, NOW)

    refund_ids = [uuid4(), uuid4()]
    refunds = performance_zeus.cancel(refund_ids, NOW + timedelta(days=5))
    assert performance_zeus.is_cancelled
    assert len(performance_zeus.active_holds(NOW)) == 0
    assert len(performance_zeus.active_purchases()) == 0

    assert len(refunds) == 2


def test_performance_cancel_refunds_upgrades_to_full(
    performance_zeus, customer_john, customer_bob
):
    performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    h1 = performance_zeus.hold(uuid4(), customer_john, 1, NOW)
    h2 = performance_zeus.hold(uuid4(), customer_bob, 2, NOW)
    p1 = performance_zeus.purchase(uuid4(), h1.id, NOW)
    performance_zeus.purchase(uuid4(), h2.id, NOW)

    r = performance_zeus.cancel_purchase(
        uuid4(), p1.id, NOW + timedelta(days=4, hours=23)
    )
    assert r.refunded_value == 0

    refund_ids = [uuid4(), uuid4()]
    refunds = performance_zeus.cancel(refund_ids, NOW + timedelta(days=5))
    assert performance_zeus.is_cancelled
    assert len(refunds) == 2

    r0 = refunds[0]
    r1 = refunds[1]
    if r0.partial_refund_id:
        assert r0.refunded_value == performance_zeus.price_per_seat - r.refunded_value
    else:
        assert r0.refunded_value == performance_zeus.price_per_seat

    if r1.partial_refund_id:
        assert r1.refunded_value == performance_zeus.price_per_seat - r.refunded_value
    else:
        assert r1.refunded_value == performance_zeus.price_per_seat


def test_performance_cancel_refunds_upgrades_to_full_2(
    performance_zeus, customer_john, customer_bob
):
    performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    h1 = performance_zeus.hold(uuid4(), customer_john, 1, NOW)
    h2 = performance_zeus.hold(uuid4(), customer_bob, 2, NOW)
    p1 = performance_zeus.purchase(uuid4(), h1.id, NOW)
    performance_zeus.purchase(uuid4(), h2.id, NOW)

    r = performance_zeus.cancel_purchase(
        uuid4(), p1.id, NOW + timedelta(days=3, hours=20)
    )
    assert r.refunded_value == Decimal("25.0")

    refund_ids = [uuid4(), uuid4()]
    refunds = performance_zeus.cancel(refund_ids, NOW + timedelta(days=5))
    assert performance_zeus.is_cancelled
    assert len(refunds) == 2

    r0 = refunds[0]
    r1 = refunds[1]
    if r0.partial_refund_id:
        assert r0.refunded_value == performance_zeus.price_per_seat - r.refunded_value
    else:
        assert r0.refunded_value == performance_zeus.price_per_seat

    if r1.partial_refund_id:
        assert r1.refunded_value == performance_zeus.price_per_seat - r.refunded_value
    else:
        assert r1.refunded_value == performance_zeus.price_per_seat


def test_performance_cancel_works_with_only_partial_refunds(
    performance_zeus, customer_john, customer_bob
):
    performance_zeus.hold(uuid4(), customer_john, 0, NOW)
    h1 = performance_zeus.hold(uuid4(), customer_john, 1, NOW)
    h2 = performance_zeus.hold(uuid4(), customer_bob, 2, NOW)
    p1 = performance_zeus.purchase(uuid4(), h1.id, NOW)
    p2 = performance_zeus.purchase(uuid4(), h2.id, NOW)

    performance_zeus.cancel_purchase(uuid4(), p1.id, NOW + timedelta(days=3, hours=20))
    performance_zeus.cancel_purchase(uuid4(), p2.id, NOW + timedelta(days=3, hours=20))
    performance_zeus.cancel([uuid4(), uuid4()], NOW + timedelta(days=5))
    assert performance_zeus.is_cancelled
