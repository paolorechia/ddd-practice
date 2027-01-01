from uuid import uuid4

from ddd_practice.model.performance import HoldId, PerformanceId, Purchase
from ddd_practice.ports.clock import ClockProvider
from ddd_practice.ports.payment_provider import (
    PaymentProvider,
    TransactionStatus,
)
from ddd_practice.ports.performance_repository import PerformanceRepository
from ddd_practice.use_cases.errors import PaymentDeclined


def purchase_hold(
    clock: ClockProvider,
    payment_provider: PaymentProvider,
    performance_repository: PerformanceRepository,
    performance_id: PerformanceId,
    hold_id: HoldId,
) -> Purchase:
    now = clock.now()

    # Fetch entities from database
    p = performance_repository.get_performance(performance_id=performance_id)
    h = p.get_hold(hold_id)

    purchase_id = uuid4()

    purchase = p.purchase(
        purchase_id=purchase_id,
        hold_id=h.id,
        now=now,
    )

    transaction = payment_provider.get_transaction_for_hold(hold_id=hold_id)

    if transaction is None or transaction.status == TransactionStatus.FAILURE:
        transaction = payment_provider.purchase_for_hold(hold_id, p.price_per_seat)

    # Only save purchase once it's confirmed to be successful
    if transaction.status == TransactionStatus.FAILURE:
        raise PaymentDeclined

    performance_repository.save_performance(p)
    return purchase
