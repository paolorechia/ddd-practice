import sqlite3
from datetime import datetime
from typing import cast
from uuid import UUID

from ddd_practice.model.performance import (
    Hold,
    HoldId,
    Performance,
    PerformanceId,
    Purchase,
    PurchaseId,
    Refund,
    RefundId,
    Seat,
    SeatId,
)
from ddd_practice.ports.performance_repository import (
    PerformanceNotFound,
    PerformanceRepository,
    WriteError,
)


class SQLitePerformanceRepository(PerformanceRepository):
    # Use for driving tests
    fail_on_save = False

    def __init__(self, database: str):
        self._performance: dict[PerformanceId, Performance] = {}
        self.connection = sqlite3.connect(database)
        self.connection.execute("CREATE TABLE IF NOT EXISTS seat(id, performance_id)")
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS hold(id, seat_id, customer_id, expiry_time, purchase_id, performance_id)"
        )
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS purchase(id, hold_id, customer_id, seat_id, refund_id, performance_id)"
        )
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS refund(id, purchase_id, refunded_value, partial_refund_id, performance_id)"
        )
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS performance(id, datetime_start, price_per_seat, is_cancelled)"
        )

    def _insert_performance(self, performance: Performance, connection):
        connection.execute(
            """
            INSERT INTO PERFORMANCE
            VALUES (?, ?, ?, ?)
            """,
            (
                performance.id.hex,
                performance.datetime_start,
                float(performance.price_per_seat),
                performance.is_cancelled,
            ),
        )

    def _insert_seats(self, performance: Performance, connection: sqlite3.Connection):
        n = performance.number_of_seats
        rows = [(i, performance.id.hex) for i in range(n)]
        connection.executemany(
            """
            INSERT into SEAT
            VALUES (?, ?)
            """,
            rows,
        )

    def _insert_holds(self, performance: Performance, connection: sqlite3.Connection):
        rows = [
            (
                hold.id.hex,
                hold.seat_id,
                hold.customer_id.hex,
                hold.expiry_time,
                hold.purchase_id,
                performance.id.hex,
            )
            for hold in performance.holds.values()
        ]
        connection.executemany(
            """
            INSERT into hold
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            rows,
        )

    def _insert_purchases(
        self, performance: Performance, connection: sqlite3.Connection
    ):
        rows = [
            (
                purchase.id.hex,
                purchase.hold_id.hex,
                purchase.customer_id.hex,
                purchase.seat_id,
                purchase.refund_id.hex if purchase.refund_id else None,
                performance.id.hex,
            )
            for purchase in performance.purchases.values()
        ]
        connection.executemany(
            """
            INSERT into purchase
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            rows,
        )

    def _insert_refunds(self, performance: Performance, connection: sqlite3.Connection):
        rows = [
            (
                refund.id.hex,
                refund.purchase_id.hex,
                float(refund.refunded_value),
                refund.partial_refund_id.hex if refund.partial_refund_id else None,
                performance.id.hex,
            )
            for refund in performance.refunds.values()
        ]
        connection.executemany(
            """
            INSERT into refund
            VALUES (?, ?, ?, ?, ?)
            """,
            rows,
        )

    def _update_performance(self, performance: Performance, connection):
        connection.execute(
            """
            UPDATE PERFORMANCE
            SET datetime_start = ?,
                price_per_seat =?, 
                is_cancelled = ?
            WHERE id = ?
            """,
            (
                performance.datetime_start,
                float(performance.price_per_seat),
                performance.is_cancelled,
                performance.id.hex,
            ),
        )

    def _update_seats(self, performance: Performance, connection: sqlite3.Connection):
        n = performance.number_of_seats
        rows = [(i, performance.id.hex) for i in range(n)]
        connection.execute(
            """
            DELETE FROM SEAT
            WHERE performance_id = ?
            """,
            [performance.id.hex],
        )
        connection.executemany(
            """
            INSERT into SEAT
            VALUES (?, ?)
            """,
            rows,
        )

    def _update_holds(self, performance: Performance, connection: sqlite3.Connection):
        rows = [
            (
                hold.seat_id,
                hold.customer_id.hex,
                hold.expiry_time,
                hold.purchase_id,
                hold.id.hex,
            )
            for hold in performance.holds.values()
        ]
        connection.executemany(
            """
            UPDATE hold
            SET seat_id=?,
                customer_id=?,
                expiry_time=?,
                purchase_id=?
            WHERE id = ?
            """,
            rows,
        )

    def _update_purchases(
        self, performance: Performance, connection: sqlite3.Connection
    ):
        rows = [
            (
                purchase.hold_id.hex,
                purchase.customer_id.hex,
                purchase.seat_id,
                purchase.refund_id.hex if purchase.refund_id else None,
                purchase.id.hex,
            )
            for purchase in performance.purchases.values()
        ]
        connection.executemany(
            """
            UPDATE purchase
            SET hold_id = ?,
                customer_id = ?,
                seat_id = ?,
                refund_id = ?
            WHERE id = ?
            """,
            rows,
        )

    def _update_refunds(self, performance: Performance, connection: sqlite3.Connection):
        rows = [
            (
                refund.purchase_id.hex,
                float(refund.refunded_value),
                refund.partial_refund_id.hex if refund.partial_refund_id else None,
                refund.id.hex,
            )
            for refund in performance.refunds.values()
        ]
        connection.executemany(
            """
            UPDATE refund
            SET purchase_id = ?,
                refunded_value = ?,
                partial_refund_id = ?
            WHERE id = ?
            """,
            rows,
        )

    def save_performance(self, performance: Performance):
        if self.fail_on_save:
            raise WriteError

        try:
            self.get_performance(performance_id=performance.id)
            self._update_performance(performance, self.connection)
            self._update_seats(performance, self.connection)
            self._update_holds(performance, self.connection)
            self._update_purchases(performance, self.connection)
            self._update_refunds(performance, self.connection)
        except PerformanceNotFound:
            self._insert_performance(performance, self.connection)
            self._insert_seats(performance, self.connection)
            self._insert_holds(performance, self.connection)
            self._insert_purchases(performance, self.connection)
            self._insert_refunds(performance, self.connection)

        self.connection.commit()

    def _get_performance(
        self, performance_id: PerformanceId, connection: sqlite3.Connection
    ) -> Performance:
        performance_result = connection.execute(
            """
            SELECT id, datetime_start, price_per_seat, is_cancelled
            FROM performance
            WHERE id = ?
            """,
            [performance_id.hex],
        )
        record = performance_result.fetchone()
        if not record:
            raise PerformanceNotFound

        return Performance(
            _id=UUID(record[0]),
            _datetime_start=datetime.fromisoformat(record[1]),
            _price_per_seat=record[2],
            _is_cancelled=record[3],
            _seats={},
        )

    def _get_seats(
        self, performance_id: PerformanceId, connection: sqlite3.Connection
    ) -> dict[SeatId, Seat]:
        seat_result = connection.execute(
            """
            SELECT id, performance_id
            FROM seat
            WHERE performance_id = ?
            """,
            ([performance_id.hex]),
        )
        seat_records = seat_result.fetchall()
        return {cast(SeatId, seat_records[0]): Seat(seat_records[0])}

    def _get_holds(
        self, performance_id: PerformanceId, connection: sqlite3.Connection
    ) -> dict[HoldId, Hold]:
        hold_result = connection.execute(
            """
            SELECT id, seat_id, customer_id, expiry_time, purchase_id
            FROM hold
            WHERE performance_id = ?
            """,
            ([performance_id.hex]),
        )
        hold_records = hold_result.fetchall()
        return {
            UUID(r[0], version=4): Hold(
                id=UUID(r[0], version=4),
                seat_id=r[1],
                customer_id=UUID(r[2], version=4),
                expiry_time=datetime.fromisoformat(r[3]),
                purchase_id=r[4],
            )
            for r in hold_records
        }

    def _get_purchases(
        self, performance_id: PerformanceId, connection: sqlite3.Connection
    ) -> dict[PurchaseId, Purchase]:
        hold_result = connection.execute(
            """
            SELECT id, hold_id, customer_id, seat_id, refund_id
            FROM purchase
            WHERE performance_id = ?
            """,
            ([performance_id.hex]),
        )
        hold_records = hold_result.fetchall()
        return {
            UUID(r[0]): Purchase(
                id=UUID(r[0]),
                hold_id=UUID(r[1]),
                customer_id=UUID(r[2]),
                seat_id=r[3],
                refund_id=UUID(r[4]) if r[4] else None,
            )
            for r in hold_records
        }

    def _get_refunds(
        self, performance_id: PerformanceId, connection: sqlite3.Connection
    ) -> dict[RefundId, Refund]:
        hold_result = connection.execute(
            """
            SELECT id, purchase_id, refunded_value, partial_refund_id
            FROM refund
            WHERE performance_id = ?
            """,
            ([performance_id.hex]),
        )
        hold_records = hold_result.fetchall()
        return {
            UUID(r[0]): Refund(
                id=UUID(r[0]),
                purchase_id=UUID(r[1]),
                refunded_value=float(r[2]),
                partial_refund_id=UUID(r[3]) if r[3] else None,
            )
            for r in hold_records
        }

    def get_performance(self, performance_id: PerformanceId) -> Performance:
        performance = self._get_performance(performance_id, self.connection)
        performance._seats = self._get_seats(performance_id, self.connection)
        performance._holds = self._get_holds(performance_id, self.connection)
        performance._purchases = self._get_purchases(performance_id, self.connection)
        performance._refunds = self._get_refunds(performance_id, self.connection)

        return performance

    def list_performances(self) -> list[PerformanceId]:
        raise NotImplementedError
