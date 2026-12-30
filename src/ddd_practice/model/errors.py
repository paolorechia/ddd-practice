class DomainError(Exception):
    pass


class InvalidSeatId(DomainError):
    pass


class InvalidHoldId(DomainError):
    pass


class InvalidRefundIdList(DomainError):
    pass


class SeatAlreadyTaken(DomainError):
    pass


class InvalidPurchaseId(DomainError):
    pass


class CustomerExceedsSeatLimit(DomainError):
    pass


class HoldIsNotActive(DomainError):
    pass


class DuplicateHold(DomainError):
    pass


class DuplicatePurchase(DomainError):
    pass


class DuplicateRefund(DomainError):
    pass


class PerformanceHasAlreadyStarted(DomainError):
    pass


class PerformanceIsCancelled(DomainError):
    pass


class CannotCreatePerformanceInPast(DomainError):
    pass
