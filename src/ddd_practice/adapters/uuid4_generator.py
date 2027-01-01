from collections.abc import Generator
from uuid import UUID, uuid4

from ddd_practice.ports.uuid_generator import UUIDGenerator


class UUID4Generator(UUIDGenerator):
    def generate_uuid(self) -> UUID:
        return uuid4()

    def uuid_generator(self) -> Generator[UUID]:
        while True:
            yield uuid4()
