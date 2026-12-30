from abc import abstractmethod

from ddd_practice.model.performance import Performance, PerformanceId


class PerformanceRepository:
    @abstractmethod
    def save_performance(self, performance: Performance):
        raise NotImplementedError

    @abstractmethod
    def get_performance(self, performance_id: PerformanceId):
        raise NotImplementedError
