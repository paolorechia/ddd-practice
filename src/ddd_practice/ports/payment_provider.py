from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from ddd_practice.model.performance import HoldId, PurchaseId


class PaymentError(Exception):
    pass


class TransactionStatus(Enum):
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"


@dataclass
class PaymentTransaction:
    hold_id: HoldId
    status: TransactionStatus
    amount: Decimal


@dataclass
class RefundTransaction:
    purchase_id: PurchaseId
    status: TransactionStatus
    amount: Decimal


class PaymentProvider(ABC):
    @abstractmethod
    def purchase_for_hold(self, hold_id: HoldId, amount: Decimal) -> PaymentTransaction:
        raise NotImplementedError

    @abstractmethod
    def get_transaction_for_hold(self, hold_id: HoldId) -> PaymentTransaction | None:
        raise NotImplementedError

    @abstractmethod
    def refund_for_purchase(
        self, purchase_id: PurchaseId, amount: Decimal
    ) -> RefundTransaction:
        raise NotImplementedError

    @abstractmethod
    def get_refunds_for_purchase(
        self, purchase_id: PurchaseId
    ) -> list[RefundTransaction] | None:
        raise NotImplementedError
