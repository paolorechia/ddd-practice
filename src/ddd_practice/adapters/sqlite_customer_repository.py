import sqlite3
from uuid import UUID

from ddd_practice.model.customer import Customer, CustomerId
from ddd_practice.ports.customer_repository import CustomerNotFound, CustomerRepository


class SQLiteCustomerRepository(CustomerRepository):
    def __init__(self, database: str):
        self.connection = sqlite3.connect(database)
        self._customer: dict[CustomerId, Customer] = {}
        self.connection.execute("CREATE TABLE IF NOT EXISTS customer(id, name)")

    def save_customer(self, customer: Customer):
        cursor = self.connection.cursor()
        try:
            self.get_customer(customer_id=customer.id)
            cursor.execute(
                """
                    UPDATE customer
                    SET name = ?
                    WHERE id = ?
                """,
                (customer.name, customer.id.hex),
            )
        except CustomerNotFound:
            cursor.execute(
                """
                INSERT INTO customer
                VALUES (?, ?)
            """,
                (customer.id.hex, customer.name),
            )
        assert cursor.rowcount == 1
        cursor.connection.commit()

    def get_customer(self, customer_id: CustomerId) -> Customer:
        query_result = self.connection.execute(
            "SELECT id, name FROM customer WHERE id = ?", [customer_id.hex]
        )
        record = query_result.fetchone()
        if record is None:
            raise CustomerNotFound

        return Customer(
            id=UUID(record[0]),
            name=record[1],
        )
