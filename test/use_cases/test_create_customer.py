from ddd_practice.adapters.in_memory_customer_repository import (
    InMemoryCustomerRepository,
)
from ddd_practice.use_cases.create_customer import create_customer


def test_create_customer():
    repository = InMemoryCustomerRepository()
    a = create_customer(repository, name="Alice")
    b = create_customer(repository, name="Bob")
    repository.save_customer(a)
    alice = repository.get_customer(a.id)

    assert alice.name == "Alice"
    assert alice.id
    assert alice.id != repository.get_customer(b.id).id
