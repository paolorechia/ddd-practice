from dataclasses import dataclass

_global_customer_ids = 0

type CustomerId = str


@dataclass
class Customer:
    id: CustomerId
    name: str

    @classmethod
    def create(cls, name: str) -> "Customer":
        global _global_customer_ids
        id_ = _global_customer_ids
        _global_customer_ids += 1
        return Customer(id_, name=name)
