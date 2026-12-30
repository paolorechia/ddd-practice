from uuid import uuid4

import pytest

from ddd_practice.adapters.in_memory_customer_repository import (
    InMemoryCustomerRepository,
)
from ddd_practice.ports.customer_repository import CustomerNotFound, CustomerRepository


@pytest.fixture(params=[InMemoryCustomerRepository])
def repository(request) -> CustomerRepository:
    return request.param()


def test_unknown_id(repository):
    with pytest.raises(CustomerNotFound):
        repository.get_customer(uuid4())
