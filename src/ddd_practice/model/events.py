from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass(frozen=True)
class DomainEvent:
    type_: type
    payload: Any
    emission_datetime: datetime


@dataclass(frozen=True)
class CustomerCreated:
    customer_id: UUID
    name: str


@dataclass(frozen=True)
class PerformanceCreated:
    performance_id: UUID
    name: str
    datetime_start: datetime
    number_of_seats: int


@dataclass(frozen=True)
class PerformanceStarted:
    performance_id: UUID


@dataclass(frozen=True)
class PerformanceCancelled:
    performance_id: UUID


@dataclass(frozen=True)
class HoldRequested:
    performance_id: UUID
    request_datetime: datetime
    expiration_datetime: datetime


@dataclass(frozen=True)
class HoldExpired:
    hold_id: UUID


@dataclass(frozen=True)
class HoldPurchased:
    purchase_id: UUID
    hold_id: UUID


@dataclass(frozen=True)
class PurchaseCancalled:
    purchase_id: UUID


@dataclass(frozen=True)
class RefundIssued:
    refund_id: UUID
    purchase_id: UUID


@dataclass(frozen=True)
class PartialRefundToppedUp:
    refund_id: UUID
    purchase_id: UUID
    parent_refund_id: UUID
