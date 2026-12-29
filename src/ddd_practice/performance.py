from copy import replace, copy
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from ddd_practice.customer import Customer, CustomerId

type SeatId = int
type HoldId = UUID

CUSTOMER_SEAT_LIMIT = 6
HOLD_EXPIRY_TIME_IN_MINUTES = 10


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


class HoldIsRefunded(DomainError):
    pass


class SalesAreClosed(DomainError):
    pass


class DuplicatePurchase(DomainError):
    pass


class PerformanceHasAlreadyStarted(DomainError):
    pass


class DuplicateHoldId(DomainError):
    pass


@dataclass
class Seat:
    id: SeatId


@dataclass(frozen=True)
class Hold:
    id: HoldId
    seat_id: SeatId
    customer_id: CustomerId
    booking_time: datetime
    expiry_time: datetime
    is_paid: bool
    is_refunded: bool

    def is_active(self, now: datetime) -> bool:
        # If it's refunded, it's always inactive
        if self.is_refunded:
            return False

        # If it's not cancelled and paid, it's always active
        if self.is_paid:
            return True

        # If it's not yet paid, and expired, then it's inactive
        # Otherwise, if not yet expired, then still active
        return not (now > self.expiry_time)


@dataclass
class Purchase:
    pass


@dataclass
class Refund:
    pass


@dataclass
class Performance:
    _datetime_start: datetime
    _price_per_seat: Decimal
    _seats: dict[SeatId, Seat]
    _holds: dict[HoldId, Hold] = field(default_factory=dict)
    _purchases: dict[SeatId, Purchase] = field(default_factory=dict)
    _refunds: dict[SeatId, Refund] = field(default_factory=dict)

    def active_holds(self, now: datetime):
        return {
            hold.seat_id: hold for hold in self._holds.values() if hold.is_active(now)
        }

    @property
    def seats(self) -> dict[SeatId, Seat]:
        return copy(self._seats)

    @property
    def datetime_start(self) -> datetime:
        return self._datetime_start

    @property
    def price_per_seat(self) -> Decimal:
        return self._price_per_seat

    @classmethod
    def create(
        cls,
        datetime_start: datetime,
        number_of_seats: int,
        price_per_seat: Decimal,
    ) -> "Performance":
        # Creates the N seats
        seats = {i: Seat(i) for i in range(number_of_seats)}

        return Performance(
            _datetime_start=datetime_start,
            _seats=seats,
            _price_per_seat=price_per_seat,
        )

    def holds_for(self, customer_id: CustomerId, now: datetime):
        return [
            h
            for h in self._holds.values()
            if h.customer_id == customer_id and h.is_active(now)
        ]

    def hold(
        self,
        id_: UUID,
        customer: Customer,
        seat_id: SeatId,
        now: datetime,
    ) -> Hold:
        if id_ in self._holds:
            raise DuplicateHoldId

        if seat_id not in self._seats:
            raise InvalidSeatId

        if seat_id in self.active_holds(now):
            raise SeatAlreadyTaken

        if now > self._datetime_start:
            raise PerformanceHasAlreadyStarted

        customer_holds = [
            h for h in self.active_holds(now).values() if h.customer_id == customer.id
        ]

        if len(customer_holds) >= CUSTOMER_SEAT_LIMIT:
            raise CustomerExceedsSeatLimit

        # Expires in 10 minutes
        expiry_time = now + timedelta(minutes=HOLD_EXPIRY_TIME_IN_MINUTES)
        # Or when Performance starts, whichever happens first
        expiry_time = min(expiry_time, self._datetime_start)

        hold = Hold(
            id=id_,
            seat_id=seat_id,
            customer_id=customer.id,
            booking_time=now,
            expiry_time=expiry_time,
            is_refunded=False,
            is_paid=False,
        )

        self._holds[hold.id] = hold
        return hold

    def purchase(
        self,
        hold_id,
        now: datetime,
    ) -> Hold:
        if now > self._datetime_start:
            raise SalesAreClosed

        hold = self._holds.get(hold_id)

        if not hold:
            raise InvalidHoldId

        if not hold.is_active(now):
            raise HoldIsNotActive

        if hold.is_refunded:
            raise HoldIsRefunded

        if hold.is_paid:
            raise DuplicatePurchase

        paid = replace(hold, is_paid=True)
        self._holds[hold.id] = paid
        return paid

    # Todo: implement refund
    # def refund(
    #     self,
    #     hold_id: HoldId
    # ) -> Hold:
    #     now = datetime.now()
    #     if now > self.datetime_start:
    #         raise SalesAreClosed
