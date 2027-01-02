from uuid import uuid4

from ddd_practice.model.customer import Customer
from ddd_practice.ports.customer_repository import CustomerRepository


def create_customer(
    customer_repository: CustomerRepository,
    name: str,
) -> Customer:
    customer_id = uuid4()
    c = Customer(customer_id, name)
    customer_repository.save_customer(c)
    return c
