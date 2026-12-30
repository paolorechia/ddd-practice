from uuid import uuid4

import pytest

from ddd_practice.adapters.in_memory_customer_repository import (
    InMemoryCustomerRepository,
)
from ddd_practice.model.customer import Customer
from ddd_practice.ports.customer_repository import CustomerNotFound, CustomerRepository


@pytest.fixture(params=[InMemoryCustomerRepository])
def repository(request) -> CustomerRepository:
    return request.param()


def test_unknown_id(repository):
    with pytest.raises(CustomerNotFound):
        repository.get_customer(uuid4())


def test_save_customer(repository):
    id1 = uuid4()
    repository.save_customer(Customer(id1, "A"))
    assert repository.get_customer(id1) == Customer(id1, "A")


def test_update_customer(repository):
    id1 = uuid4()
    repository.save_customer(Customer(id1, "A"))
    repository.save_customer(Customer(id1, "B"))
    assert repository.get_customer(id1) == Customer(id1, "B")


def test_get_customer(repository):
    id1 = uuid4()
    repository.save_customer(Customer(id1, "A"))
    assert repository.get_customer(id1) == Customer(id1, "A")
