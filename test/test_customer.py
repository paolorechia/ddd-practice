from ddd_practice.customer import (
    Customer,
)


def test_customer():
    c = Customer.create("John")
    assert c.id == 0
    assert c.name == "John"

    c2 = Customer.create("Robert")

    assert c2.id == 1
    assert c2.name == "Robert"

    assert c.id != c2.id
    assert c.name != c2.name
