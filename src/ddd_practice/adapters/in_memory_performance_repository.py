from copy import deepcopy

from ddd_practice.model.performance import Performance, PerformanceId
from ddd_practice.ports.performance_repository import (
    PerformanceNotFound,
    PerformanceRepository,
)


class InMemoryPerformanceRepository(PerformanceRepository):
    def __init__(self):
        self._performance: dict[PerformanceId, Performance] = {}

    def save_performance(self, performance):
        self._performance[performance.id] = performance

    def get_performance(self, performance_id) -> Performance:
        p = self._performance.get(performance_id)
        if not p:
            raise PerformanceNotFound

        return deepcopy(p)
