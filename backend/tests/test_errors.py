"""Every error is rendered as RFC 9457 problem details."""

from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app import errors

pytestmark = pytest.mark.anyio


def _app() -> FastAPI:
    app = FastAPI()
    errors.install(app)

    @app.get("/missing")
    async def missing() -> None:
        raise errors.NotFoundError("thing 7 does not exist")

    @app.get("/conflict")
    async def conflict() -> None:
        raise errors.ConflictError("name already taken")

    @app.get("/number")
    async def number(value: int) -> int:
        return value

    @app.get("/crash")
    async def crash() -> None:
        raise RuntimeError("secret internals")

    return app


@pytest.fixture
async def error_client() -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=_app(), raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def test_not_found_error_returns_404_problem(error_client: AsyncClient) -> None:
    response = await error_client.get("/missing")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "detail": "thing 7 does not exist",
    }


async def test_conflict_error_returns_409_problem(error_client: AsyncClient) -> None:
    response = await error_client.get("/conflict")

    assert response.status_code == 409
    assert response.json()["title"] == "Conflict"


async def test_unknown_route_returns_404_problem(error_client: AsyncClient) -> None:
    response = await error_client.get("/nope")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"


async def test_invalid_query_returns_422_problem_with_errors(
    error_client: AsyncClient,
) -> None:
    response = await error_client.get("/number", params={"value": "abc"})

    body = response.json()
    assert response.status_code == 422
    assert body["errors"][0]["loc"] == ["query", "value"]


async def test_unexpected_error_returns_500_without_internals(
    error_client: AsyncClient,
) -> None:
    response = await error_client.get("/crash")

    assert response.status_code == 500
    assert "secret internals" not in response.text
