from ddd_practice.customer import Customer, CustomerId
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import TypeAlias

SeatId: TypeAlias = int
HoldId: TypeAlias = int

_global_hold_id = 0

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


@dataclass
class Seat:
    id: SeatId


@dataclass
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
        if now > self.expiry_time:
            return False

        # Otherwise, if not yet expired, then still active
        return True


@dataclass
class Purchase:
    pass


@dataclass
class Refund:
    pass


@dataclass
class Performance:
    datetime_start: datetime
    price_per_seat: Decimal
    seats: dict[SeatId, Seat]
    holds: dict[SeatId, Hold]
    purchases: dict[SeatId, Purchase]
    refunds: dict[SeatId, Refund]

    def active_holds(self, now: datetime):
        return {
            seat_id: hold for seat_id, hold in self.holds.items() if hold.is_active(now)
        }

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
            datetime_start=datetime_start,
            seats=seats,
            price_per_seat=price_per_seat,
            holds={},
            purchases={},
            refunds={},
        )

    def create_hold(
        self,
        customer: Customer,
        seat_id: SeatId,
        now: datetime,
    ) -> Hold:
        if seat_id not in self.seats:
            raise InvalidSeatId

        if seat_id in self.active_holds(now):
            raise SeatAlreadyTaken
        
        if now > self.datetime_start:
            raise PerformanceHasAlreadyStarted

        customer_holds = [
            h for h in self.active_holds(now).values() if h.customer_id == customer.id
        ]

        if len(customer_holds) >= CUSTOMER_SEAT_LIMIT:
            raise CustomerExceedsSeatLimit

        # Calculate expiration time
        now = datetime.now()
        # Expires in 10 minutes
        expiry_time = now + timedelta(minutes=HOLD_EXPIRY_TIME_IN_MINUTES)
        # Or when Performance starts, whichever happens first
        expiry_time = min(expiry_time, self.datetime_start)

        global _global_hold_id
        _id = _global_hold_id
        _global_hold_id += 1
        hold = Hold(
            id=_id,
            seat_id=seat_id,
            customer_id=customer.id,
            booking_time=now,
            expiry_time=expiry_time,
            is_refunded=False,
            is_paid=False,
        )

        self.holds[seat_id] = hold
        return hold

    def purchase(
        self,
        hold_id,
        now: datetime,
    ) -> Hold:
        if now > self.datetime_start:
            raise SalesAreClosed

        filtered_holds = [hold for hold in self.holds.values() if hold.id == hold_id]
        if len(filtered_holds) < 1:
            raise InvalidHoldId

        if len(filtered_holds) > 1:
            raise IndexError("Data corruption error, something terrible happened")

        hold = filtered_holds[0]
        if not hold.is_active(now):
            raise HoldIsNotActive

        if hold.is_refunded:
            raise HoldIsRefunded

        if hold.is_paid:
            raise DuplicatePurchase

        hold.is_paid = True
        return hold

    # Todo: implement refund
    # def refund(
    #     self,
    #     hold_id: HoldId
    # ) -> Hold:
    #     now = datetime.now()
    #     if now > self.datetime_start:
    #         raise SalesAreClosed
