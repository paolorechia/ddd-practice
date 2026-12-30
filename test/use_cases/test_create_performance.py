from decimal import Decimal

from ddd_practice.adapters.in_memory_performance_repository import (
    InMemoryPerformanceRepository,
)
from ddd_practice.adapters.system_clock import CustomSystemClock
from ddd_practice.use_cases.create_performance import create_performance


def test_create_performance():
    system_clock = CustomSystemClock()
    repository = InMemoryPerformanceRepository()
    performance = create_performance(
        performance_repository=repository,
        clock=system_clock,
        year=2026,
        month=3,
        day=16,
        hour=19,
        minutes=30,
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
