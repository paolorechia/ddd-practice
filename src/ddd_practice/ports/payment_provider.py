from abc import ABC
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from ddd_practice.model.performance import HoldId


class PaymentError(Exception):
    pass


class PaymentStatus(Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"


@dataclass
class PaymentTransaction:
    hold_id: HoldId
    status: PaymentStatus
    amount: Decimal


class PaymentProvider(ABC):
    def purchase_for_hold(self, hold_id: HoldId, amount: Decimal) -> PaymentTransaction:
        raise NotImplementedError

    def get_transaction_for_hold(self, hold_id: HoldId) -> PaymentTransaction | None:
        raise NotImplementedError
