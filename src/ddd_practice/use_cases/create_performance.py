from decimal import Decimal
from uuid import uuid4

from ddd_practice.model.performance import Performance
from ddd_practice.ports.clock import ClockProvider
from ddd_practice.ports.performance_repository import PerformanceRepository


def create_performance(
    performance_repository: PerformanceRepository,
    clock: ClockProvider,
    year: int,
    month: int,
    day: int,
    hour: int,
    minutes: int,
    number_of_seats: int,
    price_per_seat: Decimal,
) -> Performance:
    performance_time = clock.to_py_datetime(
        year=year,
        month=month,
        day=day,
        hour=hour,
        minute=minutes,
    )
    performance_id = uuid4()
    performance = Performance.create(
        performance_id=performance_id,
        datetime_start=performance_time,
        number_of_seats=number_of_seats,
        price_per_seat=price_per_seat,
    )

    performance_repository.save_performance(performance)
    return performance
