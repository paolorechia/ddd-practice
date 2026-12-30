from decimal import Decimal

from ddd_practice.ports.payment_provider import PaymentError, PaymentProvider


class FakePaymentProvider(PaymentProvider):
    should_fail = False

    def purchase(self, amount: Decimal):
        if self.should_fail:
            raise PaymentError

        return True
