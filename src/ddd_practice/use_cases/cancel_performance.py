from ddd_practice.model.performance import PerformanceId
from ddd_practice.ports.clock import ClockProvider
from ddd_practice.ports.performance_repository import PerformanceRepository
from ddd_practice.ports.uuid_generator import UUIDGenerator


def cancel_performance(
    clock_provider: ClockProvider,
    uuid_generator: UUIDGenerator,
    performance_repository: PerformanceRepository,
    performance_id: PerformanceId,
):

    generator = uuid_generator.uuid_generator()
    p = performance_repository.get_performance(performance_id)
    p.cancel(generator, clock_provider.now())

    performance_repository.save_performance(p)
