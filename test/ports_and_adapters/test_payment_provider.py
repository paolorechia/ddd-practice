from decimal import Decimal
from uuid import uuid4

import pytest

from ddd_practice.adapters.fake_payment_provider import FakePaymentProvider
from ddd_practice.ports.payment_provider import (
    PaymentError,
    PaymentProvider,
    PaymentTransaction,
    PerformanceCancellationRefundTransaction,
    RefundTransaction,
    TransactionStatus,
)


@pytest.fixture(params=[FakePaymentProvider])
def payment_provider(request) -> PaymentProvider:
    return request.param()


def test_payment_provider(payment_provider: PaymentProvider):
    id1 = uuid4()
    assert payment_provider.purchase_for_hold(
        id1, Decimal("30.0")
    ) == PaymentTransaction(id1, TransactionStatus.SUCCESS, Decimal("30.0"))


def test_fake_provider_fails():
    fake_provider = FakePaymentProvider()
    fake_provider.should_fail = True
    id1 = uuid4()
    assert fake_provider.purchase_for_hold(id1, Decimal("30.0")) == PaymentTransaction(
        id1, TransactionStatus.FAILURE, Decimal("30.0")
    )


def test_payment_provider_duplicate_fails(payment_provider: PaymentProvider):
    id1 = uuid4()
    payment_provider.purchase_for_hold(id1, Decimal("30.0"))
    with pytest.raises(PaymentError):
        payment_provider.purchase_for_hold(id1, Decimal("30.0"))


def test_refund(payment_provider: PaymentProvider):
    id1 = uuid4()
    assert payment_provider.refund_for_purchase(
        id1, Decimal("30.0")
    ) == RefundTransaction(id1, TransactionStatus.SUCCESS, Decimal("30.0"))


def test_refund_for_cancellation(payment_provider: PaymentProvider):
    id1 = uuid4()
    assert payment_provider.refund_for_performance_cancellation(
        id1, None, Decimal("30.0")
    ) == PerformanceCancellationRefundTransaction(
        id1, None, TransactionStatus.SUCCESS, Decimal("30.0")
    )


def test_refund_for_cancellation_with_partial_refund(payment_provider: PaymentProvider):
    id2 = uuid4()
    id3 = uuid4()
    assert payment_provider.refund_for_performance_cancellation(
        id2, id3, Decimal("30.0")
    ) == PerformanceCancellationRefundTransaction(
        id2, id3, TransactionStatus.SUCCESS, Decimal("30.0")
    )


def test_refund_for_cancellation_fails(payment_provider: PaymentProvider):
    id1 = uuid4()
    fake_provider = FakePaymentProvider()
    fake_provider.should_fail = True

    assert fake_provider.refund_for_performance_cancellation(
        id1, None, Decimal("30.0")
    ) == PerformanceCancellationRefundTransaction(
        id1, None, TransactionStatus.FAILURE, Decimal("30.0")
    )
