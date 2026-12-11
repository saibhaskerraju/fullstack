"""Liveness probe."""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.anyio


async def test_get_health_returns_ok(client: AsyncClient) -> None:
    response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"message": "OK, I am healthy"}
