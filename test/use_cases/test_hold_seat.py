from datetime import timedelta

import pytest

from ddd_practice.adapters.fixed_clock import FixedClock
from ddd_practice.model.errors import InvalidSeatId, PerformanceHasAlreadyStarted
from ddd_practice.ports.customer_repository import CustomerNotFound
from ddd_practice.ports.performance_repository import PerformanceNotFound
from ddd_practice.use_cases.hold_seat import hold_seat


def test_hold_seat(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
    customer_alice,
):
    hold = hold_seat(
        clock=fixed_clock,
        performance_repository=performance_repository,
        customer_repository=customer_repository,
        performance_id=performance_beta.id,
        customer_id=customer_alice.id,
        seat_id=0,
    )
    assert hold.seat_id == 0

    stored_p = performance_repository.get_performance(performance_beta.id)

    assert len(stored_p.active_holds(fixed_clock.now())) == 1
    assert next(iter(stored_p.active_holds(fixed_clock.now()).values())) == hold


def test_hold_seat_invalid_customer_id(
    fixed_clock,
    performance_repository,
    customer_repository,
    performance_beta,
):
    with pytest.raises(CustomerNotFound):
        hold_seat(
            clock=fixed_clock,
            performance_repository=performance_repository,
            customer_repository=customer_repository,
            performance_id=performance_beta.id,
            customer_id=-1,  # type: ignore
            seat_id=0,
        )


def test_hold_seat_invalid_performance_id(
    fixed_clock,
    performance_repository,
    customer_repository,
    customer_alice,
):
    with pytest.raises(PerformanceNotFound):
        hold_seat(
            clock=fixed_clock,
            performance_repository=performance_repository,
            customer_repository=customer_repository,
            performance_id=-1,  # type: ignore
            customer_id=customer_alice.id,
            seat_id=0,
        )


def test_hold_invalid_seat_doesnt_update(
    fixed_clock,
    performance_repository,
    performance_beta,
    customer_repository,
    customer_alice,
):
    with pytest.raises(InvalidSeatId):
        hold_seat(
            clock=fixed_clock,
            performance_repository=performance_repository,
            customer_repository=customer_repository,
            performance_id=performance_beta.id,
            customer_id=customer_alice.id,
            seat_id=-1,
        )

    stored_p = performance_repository.get_performance(performance_beta.id)

    # Nothing is stored
    assert len(stored_p.active_holds(fixed_clock.now())) == 0


def test_hold_performance_has_already_started_doesnt_update(
    fixed_clock,
    performance_repository,
    performance_beta,
    customer_repository,
    customer_alice,
):
    with pytest.raises(PerformanceHasAlreadyStarted):
        hold_seat(
            clock=FixedClock(current=fixed_clock.now() + timedelta(days=365)),
            performance_repository=performance_repository,
            customer_repository=customer_repository,
            performance_id=performance_beta.id,
            customer_id=customer_alice.id,
            seat_id=0,
        )

    stored_p = performance_repository.get_performance(performance_beta.id)

    # Nothing is stored
    assert len(stored_p.active_holds(fixed_clock.now())) == 0
