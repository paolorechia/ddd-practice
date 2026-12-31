from abc import ABC, abstractmethod

from ddd_practice.model.performance import (
    Hold,
    HoldId,
    Performance,
    PerformanceId,
    Purchase,
    PurchaseId,
)


class WriteError(Exception):
    pass


class PerformanceNotFound(Exception):
    pass


class HoldNotFound(Exception):
    pass


class PerformanceRepository(ABC):
    @abstractmethod
    def save_performance(self, performance: Performance):
        raise NotImplementedError

    @abstractmethod
    def get_performance(self, performance_id: PerformanceId) -> Performance:
        raise NotImplementedError

    @abstractmethod
    def get_hold(self, performance_id: PerformanceId, hold_id: HoldId) -> Hold:
        raise NotImplementedError

    @abstractmethod
    def get_purchase(
        self, performance_id: PerformanceId, purchase_id: PurchaseId
    ) -> Purchase | None:
        raise NotImplementedError
