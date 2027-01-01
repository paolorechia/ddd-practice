from copy import copy, replace
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from ddd_practice.model.customer import Customer, CustomerId
from ddd_practice.model.errors import (
    CannotCreatePerformanceInPast,
    CustomerExceedsSeatLimit,
    DuplicateHold,
    DuplicatePurchase,
    DuplicateRefund,
    HoldIsNotActive,
    InvalidHoldId,
    InvalidPurchaseId,
    InvalidRefundIdList,
    InvalidSeatId,
    PerformanceHasAlreadyStarted,
    PerformanceIsCancelled,
    SeatAlreadyTaken,
)

type PerformanceId = UUID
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
    id: PurchaseId
    hold_id: HoldId
    customer_id: CustomerId
    seat_id: SeatId
    refund_id: UUID | None = None

    @property
    def is_active(self) -> bool:
        return self.refund_id is None


@dataclass(frozen=True)
class Refund:
    id: RefundId
    purchase_id: PurchaseId
    refunded_value: Decimal
    partial_refund_id: RefundId | None = None


@dataclass
class Performance:
    _id: PerformanceId
    _datetime_start: datetime
    _price_per_seat: Decimal
    _seats: dict[SeatId, Seat]
    _holds: dict[HoldId, Hold] = field(default_factory=dict)
    _purchases: dict[PurchaseId, Purchase] = field(default_factory=dict)
    _refunds: dict[RefundId, Refund] = field(default_factory=dict)
    _is_cancelled: bool = False

    @property
    def id(self):
        return self._id

    @property
    def is_cancelled(self):
        return self._is_cancelled

    @property
    def seats(self) -> dict[SeatId, Seat]:
        return copy(self._seats)

    @property
    def holds(self) -> dict[HoldId, Hold]:
        return copy(self._holds)

    @property
    def purchases(self) -> dict[PurchaseId, Purchase]:
        return copy(self._purchases)

    @property
    def refunds(self) -> dict[RefundId, Refund]:
        return copy(self._refunds)

    @property
    def datetime_start(self) -> datetime:
        return self._datetime_start

    @property
    def price_per_seat(self) -> Decimal:
        return self._price_per_seat

    @property
    def number_of_seats(self) -> int:
        return len(self._seats)

    def get_hold(self, hold_id: HoldId) -> Hold:
        h = self.holds.get(hold_id)
        if h is None:
            raise InvalidHoldId
        return h

    def get_purchase(self, purchase_id: PurchaseId) -> Purchase:
        p = self.purchases.get(purchase_id)
        if p is None:
            raise InvalidHoldId
        return p

    @classmethod
    def create(
        cls,
        performance_id: UUID,
        datetime_start: datetime,
        number_of_seats: int,
        price_per_seat: Decimal,
        now: datetime,
    ) -> "Performance":
        if now >= datetime_start:
            raise CannotCreatePerformanceInPast

        # Creates the N seats
        seats = {i: Seat(i) for i in range(number_of_seats)}

        return Performance(
            _id=performance_id,
            _datetime_start=datetime_start,
            _seats=seats,
            _price_per_seat=price_per_seat,
        )

    def _calculate_refund_value(
        self,
        remaining_time: timedelta,
        price_per_seat: Decimal,
        in_full: bool = False,
        already_refunded: Decimal | None = None,
    ) -> Decimal:
        if in_full or remaining_time >= timedelta(hours=48):
            refund_value = Decimal(1) * price_per_seat
        elif remaining_time >= timedelta(hours=2):
            refund_value = Decimal("0.5") * price_per_seat
        else:
            refund_value = Decimal(0)

        if already_refunded:
            refund_value = refund_value - already_refunded

        return refund_value

    def active_holds(self, now: datetime):
        if self.is_cancelled:
            return {}

        return {
            hold.seat_id: hold for hold in self._holds.values() if hold.is_active(now)
        }

    def active_purchases(self):
        if self.is_cancelled:
            return {}

        return {
            purchase.seat_id: purchase
            for purchase in self._purchases.values()
            if purchase.is_active
        }

    def holds_for(self, customer_id: CustomerId, now: datetime):
        if self.is_cancelled:
            return []

        return [
            h
            for h in self._holds.values()
            if h.customer_id == customer_id and h.is_active(now)
        ]

    def purchases_for(self, customer_id: CustomerId):
        if self.is_cancelled:
            return []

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
        if self.is_cancelled:
            raise PerformanceIsCancelled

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
        active_hold_ids = [h.id for h in customer_holds] + [
            p.hold_id for p in customer_purchases
        ]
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
        if self.is_cancelled:
            raise PerformanceIsCancelled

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

    def cancel_purchase(
        self,
        refund_id: RefundId,
        purchase_id: PurchaseId,
        now: datetime,
    ) -> Refund:
        if self.is_cancelled:
            raise PerformanceIsCancelled

        if refund_id in self._refunds:
            raise DuplicateRefund

        purchase = self._purchases.get(purchase_id)
        if not purchase:
            raise InvalidPurchaseId

        if purchase.refund_id:
            raise DuplicateRefund

        remaining_time = self._datetime_start - now
        if remaining_time <= timedelta(seconds=0):
            raise PerformanceHasAlreadyStarted

        refund_value = self._calculate_refund_value(
            remaining_time,
            self.price_per_seat,
        )

        refund = Refund(refund_id, purchase_id, refund_value)
        self._refunds[refund.id] = refund
        self._purchases[purchase_id] = replace(
            self._purchases[purchase_id], refund_id=refund.id
        )
        return refund

    def cancel(self, refund_ids: list[UUID], now: datetime) -> list[Refund]:
        if self.is_cancelled:
            raise PerformanceIsCancelled

        refunds = []
        dedup_refund_ids = list(set(refund_ids))
        active_purchases = self.active_purchases().values()
        partial_refunds = [
            r for r in self._refunds.values() if r.refunded_value != self.price_per_seat
        ]

        if len(dedup_refund_ids) != len(active_purchases) + len(partial_refunds):
            raise InvalidRefundIdList

        for rid in dedup_refund_ids:
            if rid in self._refunds:
                raise InvalidRefundIdList

        for p in active_purchases:
            refund_id = dedup_refund_ids.pop()
            refunds.append(
                Refund(
                    id=refund_id,
                    purchase_id=p.id,
                    refunded_value=self.price_per_seat,
                    partial_refund_id=None,
                )
            )
            self._purchases[p.id] = replace(p, refund_id=refund_id)

        for pr in partial_refunds:
            refund_id = dedup_refund_ids.pop()
            refunds.append(
                Refund(
                    id=refund_id,
                    purchase_id=pr.purchase_id,
                    refunded_value=max(
                        self.price_per_seat - pr.refunded_value, Decimal(0)
                    ),
                    partial_refund_id=pr.id,
                )
            )

        for r in refunds:
            self._refunds[r.id] = r

        self._is_cancelled = True
        return refunds
