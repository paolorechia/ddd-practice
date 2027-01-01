from uuid import uuid4

from ddd_practice.model.performance import PerformanceId, PurchaseId, Refund
from ddd_practice.ports.clock import ClockProvider
from ddd_practice.ports.payment_provider import (
    PaymentProvider,
    TransactionStatus,
)
from ddd_practice.ports.performance_repository import PerformanceRepository
from ddd_practice.use_cases.errors import PaymentDeclined


def cancel_purchase(
    payment_provider: PaymentProvider,
    clock_provider: ClockProvider,
    performance_repository: PerformanceRepository,
    performance_id: PerformanceId,
    purchase_id: PurchaseId,
) -> Refund:
    refund_id = uuid4()

    performance = performance_repository.get_performance(performance_id)
    refund = performance.cancel_purchase(refund_id, purchase_id, clock_provider.now())

    tx = payment_provider.get_refund_for_purchase(purchase_id)

    if not tx or tx.status != TransactionStatus.SUCCESS:
        tx = payment_provider.refund_for_purchase(purchase_id, refund.refunded_value)

    if tx.status == TransactionStatus.FAILURE:
        raise PaymentDeclined

    performance_repository.save_performance(performance)
    return refund
