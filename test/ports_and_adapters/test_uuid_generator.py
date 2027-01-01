import pytest

from ddd_practice.adapters.uuid4_generator import UUID4Generator
from ddd_practice.ports.uuid_generator import UUIDGenerator


@pytest.fixture(params=[UUID4Generator])
def uuid_generator(request) -> UUIDGenerator:
    return request.param()


def test_generate_uuid(uuid_generator):
    assert uuid_generator.generate_uuid()


def test_uuid_generator(uuid_generator):
    generator = uuid_generator.uuid_generator()
    for _ in range(10):
        assert next(generator)
