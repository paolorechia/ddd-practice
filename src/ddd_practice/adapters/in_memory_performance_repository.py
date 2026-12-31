from copy import deepcopy

from ddd_practice.model.performance import (
    Performance,
    PerformanceId,
)
from ddd_practice.ports.performance_repository import (
    PerformanceNotFound,
    PerformanceRepository,
    WriteError,
)


class InMemoryPerformanceRepository(PerformanceRepository):
    # Use for driving tests
    fail_on_save = False

    def __init__(self):
        self._performance: dict[PerformanceId, Performance] = {}

    def save_performance(self, performance: Performance):
        if self.fail_on_save:
            raise WriteError

        self._performance[performance.id] = deepcopy(performance)

    def get_performance(self, performance_id: PerformanceId) -> Performance:
        p = self._performance.get(performance_id)
        if p is None:
            raise PerformanceNotFound

        return deepcopy(p)

    def list_performances(self) -> list[PerformanceId]:
        return list(self._performance.keys())
