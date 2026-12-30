from uuid import uuid4

from ddd_practice.model.customer import (
    Customer,
)


def test_customer():
    id0 = uuid4()
    c = Customer(id0, "John")
    assert c.id == id0
    assert c.name == "John"

    id1 = uuid4()
    c2 = Customer(id1, "Robert")

    assert c2.id == id1
    assert c2.name == "Robert"

    assert c.id != c2.id
    assert c.name != c2.name
