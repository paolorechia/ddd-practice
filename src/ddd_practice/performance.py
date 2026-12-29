from ddd_practice.customer import Customer, CustomerId
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import TypeAlias

SeatId: TypeAlias = int

CUSTOMER_SEAT_LIMIT = 6

class InvalidSeatId(KeyError):
    pass


class SeatAlreadyTaken(KeyError):
    pass

class CustomerExceedsSeatLimit(TypeError):
    pass


@dataclass
class Seat:
    id: SeatId

@dataclass
class Hold:
    seat_id: SeatId
    customer_id: CustomerId
    booking_time: datetime
    expiry_time: datetime

    @property
    def is_active(self) -> bool:
        if datetime.now() > self.expiry_time:
            return False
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

    @property
    def active_holds(self):
        return {
            seat_id: hold
            for seat_id, hold in
            self.holds.items()
            if hold.is_active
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
            refunds={}
        )


    def create_hold(
        self,
        customer: Customer,
        seat_id: SeatId,
    ) -> Hold:
        if seat_id not in self.seats:
            raise InvalidSeatId

        if seat_id in self.active_holds:
            raise SeatAlreadyTaken

        customer_holds = [
            h for h in self.active_holds.values()
            if h.customer_id == customer.id
        ]

        if len(customer_holds) >= CUSTOMER_SEAT_LIMIT:
            raise CustomerExceedsSeatLimit

        # Calculate expiration time
        now = datetime.now()
        # Expires in 10 minutes
        expiry_time = now + timedelta(minutes=10)
        # Or when Performance starts, whichever happens first
        expiry_time = min(expiry_time, self.datetime_start)

        hold = Hold(
            seat_id=seat_id,
            customer_id=customer.id,
            booking_time=now,
            expiry_time=expiry_time,
        )

        self.holds[seat_id] = hold
        return hold


