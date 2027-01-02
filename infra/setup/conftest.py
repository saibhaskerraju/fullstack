"""What the tests of both scripts share."""

import importlib
from collections.abc import Iterator

import pytest
import setup
import teardown


@pytest.fixture
def prod(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The scripts as `ENV=prod` starts them. List it before `cloud`."""
    monkeypatch.setenv("ENVIRONMENT", "prod")
    importlib.reload(setup)
    importlib.reload(teardown)
    yield
    monkeypatch.delenv("ENVIRONMENT")
    importlib.reload(setup)
    importlib.reload(teardown)
