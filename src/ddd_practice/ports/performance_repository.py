from abc import abstractmethod

from ddd_practice.model.performance import Performance


class PerformanceRepository:
    @abstractmethod
    def save_performance(self, performance: Performance):
        raise NotImplementedError
