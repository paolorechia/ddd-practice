class DomainError(Exception):
    pass


class InvalidSeatId(DomainError):
    pass


class SeatAlreadyTaken(DomainError):
    pass


class CustomerExceedsSeatLimit(DomainError):
    pass


class HoldIsNotActive(DomainError):
    pass


class InvalidHoldId(DomainError):
    pass


class DuplicatePurchase(DomainError):
    pass


class PerformanceHasAlreadyStarted(DomainError):
    pass


class DuplicateHoldId(DomainError):
    pass
