from abc import ABC, abstractmethod

from ddd_practice.model.customer import Customer, CustomerId


class CustomerNotFound(Exception):
    pass


class CustomerRepository(ABC):
    @abstractmethod
    def save_customer(self, customer: Customer):
        raise NotImplementedError

    @abstractmethod
    def get_customer(self, customer_id: CustomerId) -> Customer:
        raise NotImplementedError
