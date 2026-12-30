from copy import deepcopy

from ddd_practice.model.customer import Customer, CustomerId
from ddd_practice.ports.customer_repository import CustomerNotFound, CustomerRepository


class InMemoryCustomerRepository(CustomerRepository):
    def __init__(self):
        self._customer: dict[CustomerId, Customer] = {}

    def save_customer(self, customer):
        self._customer[customer.id] = deepcopy(customer)

    def get_customer(self, customer_id) -> Customer:
        c = self._customer.get(customer_id)

        if c is None:
            raise CustomerNotFound

        return deepcopy(c)
