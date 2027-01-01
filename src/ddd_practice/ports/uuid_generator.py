from abc import ABC, abstractmethod
from collections.abc import Generator
from uuid import UUID


class UUIDGenerator(ABC):
    @abstractmethod
    def generate_uuid(self) -> UUID:
        raise NotImplementedError

    @abstractmethod
    def uuid_generator(self) -> Generator[UUID]:
        raise NotImplementedError
