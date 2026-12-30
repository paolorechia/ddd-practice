from uuid import uuid4

from ddd_practice.adapters.in_memory_customer_repository import CustomerRepository
from ddd_practice.model.customer import Customer


def create_customer(customer_repository: CustomerRepository, name: str) -> Customer:
    customer_id = uuid4()
    c = Customer(customer_id, name)
    customer_repository.save_customer(c)
    return c
