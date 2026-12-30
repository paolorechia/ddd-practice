from datetime import datetime
from decimal import Decimal

from ddd_practice.adapters.fixed_clock import FixedClock
from ddd_practice.adapters.in_memory_performance_repository import (
    InMemoryPerformanceRepository,
)
from ddd_practice.use_cases.create_performance import create_performance


def test_create_performance():
    clock_current_time = datetime(year=2026, month=1, day=10, hour=10, minute=10)
    fixed_clock = FixedClock(clock_current_time)
    repository = InMemoryPerformanceRepository()
    performance_time = datetime(
        year=2026,
        month=3,
        day=16,
        hour=19,
        minute=30,
    )
    performance = create_performance(
        clock=fixed_clock,
        performance_repository=repository,
        performance_start_time=performance_time,
        number_of_seats=150,
        price_per_seat=Decimal("30.0"),
    )

    assert performance.number_of_seats == 150
    assert performance.price_per_seat == Decimal("30.0")
    assert performance.datetime_start.year == 2026
    assert performance.datetime_start.month == 3
    assert performance.datetime_start.day == 16
    assert performance.datetime_start.hour == 19
    assert performance.datetime_start.minute == 30
