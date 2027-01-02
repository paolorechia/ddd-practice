from ddd_practice.use_cases.create_customer import create_customer


def test_create_customer(fixed_clock, customer_repository, event_bus):
    a = create_customer(fixed_clock, customer_repository, event_bus, name="Alice")
    b = create_customer(fixed_clock, customer_repository, event_bus, name="Bob")
    customer_repository.save_customer(a)
    alice = customer_repository.get_customer(a.id)

    assert alice.name == "Alice"
    assert alice.id
    assert alice.id != customer_repository.get_customer(b.id).id
