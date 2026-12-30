from uuid import uuid4

import pytest

from ddd_practice.adapters.in_memory_performance_repository import (
    InMemoryPerformanceRepository,
)
from ddd_practice.ports.performance_repository import (
    PerformanceNotFound,
    PerformanceRepository,
)


@pytest.fixture(params=[InMemoryPerformanceRepository])
def repository(request) -> PerformanceRepository:
    return request.param()


def test_unknown_id(repository):
    with pytest.raises(PerformanceNotFound):
        repository.get_performance(uuid4())
