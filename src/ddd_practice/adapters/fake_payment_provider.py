from copy import deepcopy
from decimal import Decimal

from ddd_practice.model.performance import PurchaseId
from ddd_practice.ports.payment_provider import (
    PaymentError,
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
        # Rejects duplicate purchases
        existing_transaction = self.transactions.get(purchase_id)
        if existing_transaction:
            raise PaymentError

        if self.should_fail:
            self.transactions[purchase_id] = PaymentTransaction(
                purchase_id, PaymentStatus.FAILURE, amount
            )

        else:
            self.transactions[purchase_id] = PaymentTransaction(
                purchase_id, PaymentStatus.SUCCESS, amount
            )

        return deepcopy(self.transactions[purchase_id])

    def get_transaction(self, purchase_id: PurchaseId) -> PaymentTransaction | None:
        return deepcopy(self.transactions.get(purchase_id))

    def get_transactions(self) -> dict[PurchaseId, PaymentTransaction]:
        return deepcopy(self.transactions)
