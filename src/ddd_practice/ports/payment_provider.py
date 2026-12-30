from abc import ABC
from decimal import Decimal


class PaymentError(Exception):
    pass


class PaymentProvider(ABC):
    def purchase(self, amount: Decimal):
        raise NotImplementedError
