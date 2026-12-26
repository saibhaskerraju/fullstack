"""Shared fixtures. Non-secret settings get test defaults before the app is imported."""

import os
from collections.abc import AsyncIterator

import pytest

NAMESPACE = "fullstack"

os.environ.setdefault("ENV_MODE", "test")
os.environ.setdefault("HOST", "127.0.0.1")
os.environ.setdefault("PORT", "8000")
os.environ.setdefault("OTEL_SERVICE_NAMESPACE", NAMESPACE)
os.environ.setdefault("OTEL_SERVICE_NAME", "backend-test")

from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture
def anyio_backend() -> str:
    """Run async tests on asyncio only."""
    return "asyncio"


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """HTTP client calling the app in-process."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
