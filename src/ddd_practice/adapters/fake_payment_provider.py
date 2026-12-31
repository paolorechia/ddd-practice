from copy import deepcopy
from decimal import Decimal

from ddd_practice.model.performance import HoldId
from ddd_practice.ports.payment_provider import (
    PaymentError,
    PaymentProvider,
    PaymentStatus,
    PaymentTransaction,
)


class FakePaymentProvider(PaymentProvider):
    should_fail = False
    transactions: dict[HoldId, PaymentTransaction]

    def __init__(self):
        self.transactions = {}

    def purchase_for_hold(self, hold_id: HoldId, amount: Decimal) -> PaymentTransaction:
        # Rejects duplicate purchases
        existing_transaction = self.transactions.get(hold_id)
        if (
            existing_transaction
            and existing_transaction.status != PaymentStatus.FAILURE
        ):
            raise PaymentError

        self.transactions[hold_id] = PaymentTransaction(
            hold_id, PaymentStatus.SUCCESS, amount
        )

        if self.should_fail:
            self.transactions[hold_id] = PaymentTransaction(
                hold_id, PaymentStatus.FAILURE, amount
            )

        return deepcopy(self.transactions[hold_id])

    def get_transaction_for_hold(self, hold_id: HoldId) -> PaymentTransaction | None:
        return deepcopy(self.transactions.get(hold_id))

    def get_transactions(self) -> dict[HoldId, PaymentTransaction]:
        return deepcopy(self.transactions)
