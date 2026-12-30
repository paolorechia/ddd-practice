from ddd_practice.model.customer import Customer, CustomerId
from ddd_practice.ports.customer_repository import CustomerRepository


class InMemoryCustomerRepository(CustomerRepository):
    def __init__(self):
        self._customer: dict[CustomerId, Customer] = {}

    def save_customer(self, customer):
        self._customer[customer.id] = customer

    def get_customer(self, customer_id) -> Customer:
        return self._customer[customer_id]
