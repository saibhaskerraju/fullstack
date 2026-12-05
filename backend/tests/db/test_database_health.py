"""Readiness probe against the real database."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.anyio


async def test_get_database_health_returns_ok(
    client: AsyncClient, session: AsyncSession
) -> None:
    response = await client.get("/api/health/db")

    assert response.status_code == 200
    assert response.json() == {"database": "ok"}
