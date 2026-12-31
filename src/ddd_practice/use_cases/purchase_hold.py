from uuid import uuid4

from ddd_practice.model.performance import HoldId, PerformanceId, Purchase
from ddd_practice.ports.clock import ClockProvider
from ddd_practice.ports.payment_provider import (
    PaymentProvider,
    PaymentStatus,
    PaymentTransaction,
)
from ddd_practice.ports.performance_repository import PerformanceRepository


def purchase_hold(
    clock: ClockProvider,
    payment_provider: PaymentProvider,
    performance_repository: PerformanceRepository,
    performance_id: PerformanceId,
    hold_id: HoldId,
) -> tuple[Purchase | None, PaymentTransaction]:
    now = clock.now()

    # Fetch entities from database
    p = performance_repository.get_performance(performance_id=performance_id)
    h = performance_repository.get_hold(performance_id=performance_id, hold_id=hold_id)

    purchase_id = h.purchase_id if h.purchase_id else uuid4()

    purchase = p.purchase(
        purchase_id=purchase_id,
        hold_id=h.id,
        now=now,
    )
    new_transaction = None

    existing_transaction = payment_provider.get_transaction_for_hold(hold_id=hold_id)

    if not existing_transaction or existing_transaction.status == PaymentStatus.FAILURE:
        new_transaction = payment_provider.purchase_for_hold(hold_id, p.price_per_seat)

    transaction = new_transaction if new_transaction else existing_transaction

    assert transaction, "Invalid state, should have a transaction here"

    # Only save purchase once it's confirmed to be successful
    if transaction.status == PaymentStatus.SUCCESS:
        performance_repository.save_performance(p)
        return purchase, transaction

    return None, transaction
