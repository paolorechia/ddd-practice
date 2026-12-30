from dataclasses import dataclass
from uuid import UUID

type CustomerId = UUID


@dataclass
class Customer:
    id: CustomerId
    name: str
