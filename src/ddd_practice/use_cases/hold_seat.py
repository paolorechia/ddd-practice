# from datetime import datetime
# from decimal import Decimal
# from uuid import uuid4

# from ddd_practice.model.performance import Performance
# from ddd_practice.ports.clock import ClockProvider
# from ddd_practice.ports.performance_repository import PerformanceRepository


# def hold_seat(
#     clock: ClockProvider,
#     performance_repository: PerformanceRepository,
#     performance: Performance,
#     performance_start_time: datetime,
#     number_of_seats: int,
#     price_per_seat: Decimal,
# ) -> Performance:
#     hold_id = uuid4()
#     now = clock.now()

#     performance = Performance.create(
#         performance_id=performance_id,
#         datetime_start=performance_start_time,
#         number_of_seats=number_of_seats,
#         price_per_seat=price_per_seat,
#         now=now,
#     )
#     performance.hold(hold_id, customer, seat)

#     performance_repository.save_performance(performance)
#     return performance
