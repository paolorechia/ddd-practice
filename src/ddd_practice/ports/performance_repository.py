from abc import ABC, abstractmethod

from ddd_practice.model.performance import (
    Performance,
    PerformanceId,
)


class WriteError(Exception):
    pass


class PerformanceNotFound(Exception):
    pass


class PerformanceRepository(ABC):
    @abstractmethod
    def save_performance(self, performance: Performance):
        raise NotImplementedError

    @abstractmethod
    def get_performance(self, performance_id: PerformanceId) -> Performance:
        raise NotImplementedError
