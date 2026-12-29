from copy import copy, replace
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from ddd_practice.customer import Customer, CustomerId
from ddd_practice.errors import (
    CustomerExceedsSeatLimit,
    DuplicateHold,
    DuplicatePurchase,
    DuplicateRefund,
    HoldIsNotActive,
    InvalidHoldId,
    InvalidPurchaseId,
    InvalidSeatId,
    PerformanceHasAlreadyStarted,
    SeatAlreadyTaken,
)

type SeatId = int
type HoldId = UUID
type PurchaseId = UUID
type RefundId = UUID

CUSTOMER_SEAT_LIMIT = 6
HOLD_EXPIRY_TIME_IN_MINUTES = 10


@dataclass(frozen=True)
class Seat:
    id: SeatId


@dataclass(frozen=True)
class Hold:
    id: HoldId
    seat_id: SeatId
    customer_id: CustomerId
    expiry_time: datetime
    purchase_id: UUID | None = None

    def is_active(self, now: datetime) -> bool:
        return not (now >= self.expiry_time) and self.purchase_id is None


@dataclass(frozen=True)
class Purchase:
    id: UUID
    hold_id: HoldId
    customer_id: CustomerId
    seat_id: SeatId
    refund_id: UUID | None = None

    @property
    def is_active(self) -> bool:
        return self.refund_id is None


@dataclass(frozen=True)
class Refund:
    id: UUID
    purchase_id: PurchaseId
    refunded_value: Decimal


@dataclass
class Performance:
    _datetime_start: datetime
    _price_per_seat: Decimal
    _seats: dict[SeatId, Seat]
    _holds: dict[HoldId, Hold] = field(default_factory=dict)
    _purchases: dict[PurchaseId, Purchase] = field(default_factory=dict)
    _refunds: dict[RefundId, Refund] = field(default_factory=dict)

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

    def _calculate_refund_value(
        self, remaining_time: timedelta, price_per_seat: Decimal
    ) -> Decimal:
        if remaining_time >= timedelta(hours=48):
            return Decimal(1) * price_per_seat
        if remaining_time >= timedelta(hours=2):
            return Decimal("0.5") * price_per_seat
        return Decimal(0)

    def active_holds(self, now: datetime):
        return {
            hold.seat_id: hold for hold in self._holds.values() if hold.is_active(now)
        }

    def active_purchases(self):
        return {
            purchase.seat_id: purchase
            for purchase in self._purchases.values()
            if purchase.is_active
        }

    def holds_for(self, customer_id: CustomerId, now: datetime):
        return [
            h
            for h in self._holds.values()
            if h.customer_id == customer_id and h.is_active(now)
        ]

    def purchases_for(self, customer_id: CustomerId):
        return [
            p
            for p in self._purchases.values()
            if p.customer_id == customer_id and p.is_active
        ]

    def hold(
        self,
        id_: UUID,
        customer: Customer,
        seat_id: SeatId,
        now: datetime,
    ) -> Hold:
        if id_ in self._holds:
            raise DuplicateHold

        if seat_id not in self._seats:
            raise InvalidSeatId

        if seat_id in self.active_holds(now) or seat_id in self.active_purchases():
            raise SeatAlreadyTaken

        if now >= self._datetime_start:
            raise PerformanceHasAlreadyStarted

        customer_holds = self.holds_for(customer.id, now)
        customer_purchases = self.purchases_for(customer.id)
        active_hold_ids = set(
            [h.id for h in customer_holds] + [p.hold_id for p in customer_purchases]
        )
        if len(active_hold_ids) >= CUSTOMER_SEAT_LIMIT:
            raise CustomerExceedsSeatLimit

        # Expires in 10 minutes
        expiry_time = now + timedelta(minutes=HOLD_EXPIRY_TIME_IN_MINUTES)
        # Or when Performance starts, whichever happens first
        expiry_time = min(expiry_time, self._datetime_start)

        hold = Hold(
            id=id_,
            seat_id=seat_id,
            customer_id=customer.id,
            expiry_time=expiry_time,
        )

        self._holds[hold.id] = hold
        return hold

    def purchase(
        self,
        purchase_id,
        hold_id,
        now: datetime,
    ) -> Purchase:
        if now >= self._datetime_start:
            raise PerformanceHasAlreadyStarted

        if purchase_id in self._purchases:
            raise DuplicatePurchase

        hold = self._holds.get(hold_id)

        if not hold:
            raise InvalidHoldId

        if hold.purchase_id is not None:
            raise DuplicatePurchase

        if not hold.is_active(now):
            raise HoldIsNotActive

        purchase = Purchase(
            purchase_id,
            hold_id,
            hold.customer_id,
            hold.seat_id,
        )
        self._purchases[purchase_id] = purchase
        self._holds[hold_id] = replace(self._holds[hold_id], purchase_id=purchase_id)
        return purchase

    def refund(
        self, refund_id: RefundId, purchase_id: PurchaseId, now: datetime
    ) -> Refund:
        if now >= self.datetime_start:
            raise PerformanceHasAlreadyStarted

        if refund_id in self._refunds:
            raise DuplicateRefund

        purchase = self._purchases.get(purchase_id)
        if not purchase:
            raise InvalidPurchaseId

        if purchase.refund_id:
            raise DuplicateRefund

        remaining_time = self._datetime_start - now
        if remaining_time < timedelta(seconds=0):
            raise PerformanceHasAlreadyStarted

        refund_value = self._calculate_refund_value(remaining_time, self.price_per_seat)
        refund = Refund(refund_id, purchase_id, refund_value)
        self._refunds[refund.id] = refund
        self._purchases[purchase_id] = replace(
            self._purchases[purchase_id], refund_id=refund.id
        )
        return refund
