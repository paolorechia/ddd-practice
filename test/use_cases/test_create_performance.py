from datetime import UTC, datetime
from decimal import Decimal

import pytest

from ddd_practice.adapters.fixed_clock import FixedClock
from ddd_practice.adapters.in_memory_performance_repository import (
    InMemoryPerformanceRepository,
)
from ddd_practice.model.errors import CannotCreatePerformanceInPast
from ddd_practice.use_cases.create_performance import create_performance


def test_create_performance():
    clock_current_time = datetime(
        year=2026, month=1, day=10, hour=10, minute=10, tzinfo=UTC
    )
    fixed_clock = FixedClock(clock_current_time)
    repository = InMemoryPerformanceRepository()
    performance_time = datetime(
        year=2026, month=3, day=16, hour=19, minute=30, tzinfo=UTC
    )
    p = create_performance(
        clock=fixed_clock,
        performance_repository=repository,
        performance_start_time=performance_time,
        number_of_seats=150,
        price_per_seat=Decimal("30.0"),
    )

    stored_performance = repository.get_performance(p.id)

    assert stored_performance.number_of_seats == 150
    assert stored_performance.price_per_seat == Decimal("30.0")
    assert stored_performance.datetime_start.year == 2026
    assert stored_performance.datetime_start.month == 3
    assert stored_performance.datetime_start.day == 16
    assert stored_performance.datetime_start.hour == 19
    assert stored_performance.datetime_start.minute == 30


def test_create_performance_in_past_fails():
    clock_current_time = datetime(
        year=2026, month=1, day=10, hour=10, minute=10, tzinfo=UTC
    )
    fixed_clock = FixedClock(clock_current_time)
    repository = InMemoryPerformanceRepository()
    performance_time = datetime(
        year=2026, month=1, day=9, hour=10, minute=9, tzinfo=UTC
    )
    with pytest.raises(CannotCreatePerformanceInPast):
        create_performance(
            clock=fixed_clock,
            performance_repository=repository,
            performance_start_time=performance_time,
            number_of_seats=150,
            price_per_seat=Decimal("30.0"),
        )

    assert len(repository.list_performances()) == 0
