from ddd_practice.model.performance import PerformanceId
from ddd_practice.ports.clock import ClockProvider
from ddd_practice.ports.payment_provider import PaymentProvider
from ddd_practice.ports.performance_repository import PerformanceRepository
from ddd_practice.ports.uuid_generator import UUIDGenerator


def cancel_performance(
    clock_provider: ClockProvider,
    uuid_generator: UUIDGenerator,
    performance_repository: PerformanceRepository,
    performance_id: PerformanceId,
    payment_provider: PaymentProvider,
):

    generator = uuid_generator.uuid_generator()
    p = performance_repository.get_performance(performance_id)
    refunds = p.cancel(generator, clock_provider.now())

    performance_repository.save_performance(p)

    # Since we have a batch of refunds, this could go wrong in a different number of ways
    # We try to refund everyone, but if it fails, we cannot fix it in this use case
    # A separate retry mechanism must be developed to ensure all refunds are issued
    for r in refunds:
        payment_provider.refund_for_performance_cancellation(
            r.purchase_id, r.partial_refund_id, r.refunded_value
        )
