from abc import ABC
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from ddd_practice.model.performance import PurchaseId


class PaymentError(Exception):
    pass


class PaymentStatus(Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"


@dataclass
class PaymentTransaction:
    purchase_id: PurchaseId
    status: PaymentStatus
    amount: Decimal


class PaymentProvider(ABC):
    def purchase(self, purchase_id: PurchaseId, amount: Decimal) -> PaymentTransaction:
        raise NotImplementedError

    def get_transaction(self, purchase_id: PurchaseId) -> PaymentTransaction | None:
        raise NotImplementedError
