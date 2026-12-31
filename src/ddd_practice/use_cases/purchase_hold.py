from uuid import uuid4

from ddd_practice.model.performance import HoldId, PerformanceId, Purchase
from ddd_practice.ports.clock import ClockProvider
from ddd_practice.ports.payment_provider import PaymentProvider, PaymentStatus
from ddd_practice.ports.performance_repository import PerformanceRepository


def purchase_hold(
    clock: ClockProvider,
    payment_provider: PaymentProvider,
    performance_repository: PerformanceRepository,
    performance_id: PerformanceId,
    hold_id: HoldId,
) -> Purchase:
    purchase_id = uuid4()
    now = clock.now()

    # Fetch entities from database
    p = performance_repository.get_performance(performance_id=performance_id)
    h = performance_repository.get_hold(performance_id=performance_id, hold_id=hold_id)

    # Apply model changes, which modifies p
    purchase = p.purchase(
        purchase_id=purchase_id,
        hold_id=h.id,
        now=now,
    )

    payment_transaction = payment_provider.purchase(purchase_id, p.price_per_seat)

    # Save update if payment is successful
    if payment_transaction.status == PaymentStatus.SUCCESS:
        performance_repository.save_performance(p)

    # Otherwise do not
    return purchase
