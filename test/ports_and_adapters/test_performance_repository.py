from copy import deepcopy
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from ddd_practice.adapters.in_memory_performance_repository import (
    InMemoryPerformanceRepository,
)
from ddd_practice.model.performance import (
    Hold,
    HoldId,
    Performance,
    Purchase,
    PurchaseId,
    Refund,
    RefundId,
    Seat,
    SeatId,
)
from ddd_practice.ports.performance_repository import (
    HoldNotFound,
    PerformanceNotFound,
    PerformanceRepository,
)

REFUND_ID = uuid4()


@pytest.fixture(params=[InMemoryPerformanceRepository])
def repository(request) -> PerformanceRepository:
    return request.param()


@pytest.fixture()
def seats() -> dict[SeatId, Seat]:
    return {i: Seat(i) for i in range(10)}


@pytest.fixture()
def holds() -> dict[HoldId, Hold]:
    id0 = uuid4()
    id1 = uuid4()
    id2 = uuid4()
    expiry_time = datetime.now() + timedelta(minutes=1)
    return {
        id0: Hold(id0, 0, uuid4(), expiry_time),
        id1: Hold(id1, 1, uuid4(), datetime.now()),
        id2: Hold(id2, 1, uuid4(), datetime.now()),
    }


@pytest.fixture()
def purchases(holds) -> dict[PurchaseId, Purchase]:
    hold_ids = list(holds.keys())
    hold2 = holds[hold_ids[-1]]
    hold1 = holds[hold_ids[-2]]

    id0 = uuid4()
    id1 = uuid4()
    return {
        id0: Purchase(id0, hold1.id, hold1.customer_id, hold1.seat_id),
        id1: Purchase(
            id1, hold2.id, hold2.customer_id, hold2.seat_id, refund_id=REFUND_ID
        ),
    }


@pytest.fixture()
def refunds(purchases) -> dict[RefundId, Refund]:
    purchase = next(iter([p for p in purchases.values() if p.refund_id == REFUND_ID]))
    return {
        REFUND_ID: Refund(
            REFUND_ID,
            purchase_id=purchase.id,
            refunded_value=Decimal("10.0"),
            partial_refund_id=None,
        )
    }


def test_unknown_id(repository):
    with pytest.raises(PerformanceNotFound):
        repository.get_performance(uuid4())


def test_save_performance(repository, seats, holds, purchases, refunds):
    id1 = uuid4()
    now = datetime.now()
    price_per_seat = Decimal("20.0")
    repository.save_performance(
        Performance(id1, now, price_per_seat, seats, holds, purchases, refunds)
    )
    saved_performance = repository.get_performance(id1)

    assert saved_performance.id == id1
    assert saved_performance.datetime_start == now
    assert saved_performance.price_per_seat == price_per_seat
    assert saved_performance.holds == holds
    assert saved_performance.purchases == purchases
    assert saved_performance.refunds == refunds


def test_update_performance(repository, seats, holds, purchases, refunds):
    id1 = uuid4()
    now = datetime.now(UTC)
    price_per_seat = Decimal("20.0")
    repository.save_performance(
        Performance(id1, now, price_per_seat, seats, holds, purchases, refunds)
    )
    saved_performance = repository.get_performance(id1)

    p = deepcopy(saved_performance)
    p.cancel([uuid4(), uuid4()], now)

    repository.save_performance(p)
    updated_performance = repository.get_performance(id1)

    assert updated_performance.id == id1
    assert len(updated_performance.refunds) == len(saved_performance.refunds) + 2
    assert saved_performance.is_cancelled == False
    assert updated_performance.is_cancelled == True


def test_unsaved_changes(repository, seats, holds, purchases, refunds):
    id1 = uuid4()
    now = datetime.now(UTC)
    price_per_seat = Decimal("20.0")
    repository.save_performance(
        Performance(id1, now, price_per_seat, seats, holds, purchases, refunds)
    )
    saved_performance = repository.get_performance(id1)
    p = deepcopy(saved_performance)
    p.cancel([uuid4(), uuid4()], now)

    original_performance = repository.get_performance(id1)

    assert original_performance.id == id1
    assert len(original_performance.refunds) == len(saved_performance.refunds)
    assert original_performance.is_cancelled == False


def test_get_hold(repository, seats, holds, purchases, refunds):
    id1 = uuid4()
    now = datetime.now()
    price_per_seat = Decimal("20.0")
    repository.save_performance(
        Performance(id1, now, price_per_seat, seats, holds, purchases, refunds)
    )
    saved_performance = repository.get_performance(id1)
    h = next(iter(saved_performance.holds.values()))
    retrieved_h = repository.get_hold(saved_performance.id, hold_id=h.id)
    assert retrieved_h == h


def test_get_hold_not_found(repository, seats, holds, purchases, refunds):
    id1 = uuid4()
    now = datetime.now()
    price_per_seat = Decimal("20.0")
    repository.save_performance(
        Performance(id1, now, price_per_seat, seats, holds, purchases, refunds)
    )
    with pytest.raises(HoldNotFound):
        repository.get_hold(id1, hold_id=-1)
