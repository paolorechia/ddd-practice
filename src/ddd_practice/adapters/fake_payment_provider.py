from collections import defaultdict
from copy import deepcopy
from decimal import Decimal

from ddd_practice.model.performance import HoldId, PurchaseId
from ddd_practice.ports.payment_provider import (
    PaymentError,
    PaymentProvider,
    PaymentTransaction,
    RefundTransaction,
    TransactionStatus,
)


class FakePaymentProvider(PaymentProvider):
    should_fail = False
    transactions: dict[HoldId, PaymentTransaction]
    refund_transactions: dict[PurchaseId, list[RefundTransaction]]

    def __init__(self):
        self.transactions = {}
        self.refund_transactions = defaultdict(list)

    def purchase_for_hold(self, hold_id: HoldId, amount: Decimal) -> PaymentTransaction:
        # Rejects duplicate purchases
        existing_transaction = self.transactions.get(hold_id)
        if (
            existing_transaction
            and existing_transaction.status != TransactionStatus.FAILURE
        ):
            raise PaymentError

        self.transactions[hold_id] = PaymentTransaction(
            hold_id, TransactionStatus.SUCCESS, amount
        )

        if self.should_fail:
            self.transactions[hold_id] = PaymentTransaction(
                hold_id, TransactionStatus.FAILURE, amount
            )

        return deepcopy(self.transactions[hold_id])

    def get_transaction_for_hold(self, hold_id: HoldId) -> PaymentTransaction | None:
        return deepcopy(self.transactions.get(hold_id))

    def get_transactions(self) -> dict[HoldId, PaymentTransaction]:
        return deepcopy(self.transactions)

    def refund_for_purchase(
        self, purchase_id: PurchaseId, amount: Decimal
    ) -> RefundTransaction:
        tx = RefundTransaction(
            purchase_id=purchase_id,
            status=TransactionStatus.SUCCESS,
            amount=amount,
        )
        if self.should_fail:
            tx.status = TransactionStatus.FAILURE

        self.refund_transactions[purchase_id].append(tx)
        return tx

    def get_refunds_for_purchase(
        self, purchase_id: PurchaseId
    ) -> list[RefundTransaction] | None:
        return deepcopy(self.refund_transactions.get(purchase_id))
