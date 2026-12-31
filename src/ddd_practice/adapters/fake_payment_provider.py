from decimal import Decimal

from ddd_practice.model.performance import PurchaseId
from ddd_practice.ports.payment_provider import (
    PaymentProvider,
    PaymentStatus,
    PaymentTransaction,
)


class FakePaymentProvider(PaymentProvider):
    should_fail = False
    transactions: dict[PurchaseId, PaymentTransaction]

    def __init__(self):
        self.transactions = {}

    def purchase(self, purchase_id: PurchaseId, amount: Decimal) -> PaymentTransaction:
        if self.should_fail:
            self.transactions[purchase_id] = PaymentTransaction(
                purchase_id, PaymentStatus.FAILURE, amount
            )

        else:
            self.transactions[purchase_id] = PaymentTransaction(
                purchase_id, PaymentStatus.SUCCESS, amount
            )

        return self.transactions[purchase_id]
