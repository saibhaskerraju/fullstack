"""Worked example, removed by `task init`: a resource's unit tier.

What this tier owns (ADR-008): the branches a request cannot reach from
outside, and the validation rules. The status codes, headers and
problem-details bodies are Bruno's, and the screens are Playwright's; they are
not repeated here.
"""

import uuid
from http import HTTPStatus

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ConflictError, NotFoundError
from app.schemas.todos import TodoCreate, TodoUpdate
from app.services import todos as service

pytestmark = pytest.mark.anyio


async def test_create_todo_with_a_title_returns_it_with_an_id(
    session: AsyncSession,
) -> None:
    """AC1: a created todo comes back with an id and both timestamps."""
    todo = await service.create_todo(session, TodoCreate(title="write the plan"))

    assert todo.title == "write the plan"
    assert todo.done is False
    assert todo.created_at is not None and todo.updated_at is not None


async def test_create_todo_with_a_duplicate_title_raises_conflict(
    session: AsyncSession,
) -> None:
    """AC2: the database's unique constraint surfaces as a conflict, not a 500."""
    await service.create_todo(session, TodoCreate(title="only once"))

    with pytest.raises(ConflictError):
        await service.create_todo(session, TodoCreate(title="only once"))


async def test_get_todo_with_an_unknown_id_raises_not_found(
    session: AsyncSession,
) -> None:
    """AC3: an id nothing was stored under is not found."""
    with pytest.raises(NotFoundError):
        await service.get_todo(session, uuid.uuid4())


async def test_update_todo_with_one_field_leaves_the_others(
    session: AsyncSession,
) -> None:
    """AC4: PATCH changes only the fields the body names."""
    created = await service.create_todo(session, TodoCreate(title="half done"))

    updated = await service.update_todo(session, created.id, TodoUpdate(done=True))

    assert (updated.title, updated.done) == ("half done", True)


async def test_update_todo_with_an_unknown_id_raises_not_found(
    session: AsyncSession,
) -> None:
    """AC4: patching an id nothing was stored under is not found."""
    with pytest.raises(NotFoundError):
        await service.update_todo(session, uuid.uuid4(), TodoUpdate(done=True))


async def test_delete_todo_removes_it_and_a_second_delete_is_not_found(
    session: AsyncSession,
) -> None:
    """AC5: delete is not idempotent in its status; the second one is a 404."""
    created = await service.create_todo(session, TodoCreate(title="to remove"))

    await service.delete_todo(session, created.id)

    with pytest.raises(NotFoundError):
        await service.delete_todo(session, created.id)


async def test_list_todos_pages_and_reports_the_total(session: AsyncSession) -> None:
    """AC6: a page carries its slice and the total the client needs."""
    for index in range(3):
        await service.create_todo(session, TodoCreate(title=f"item {index}"))

    page = await service.list_todos(session, limit=2, offset=0)

    assert (len(page.items), page.total, page.limit, page.offset) == (2, 3, 2, 0)


@pytest.mark.parametrize(
    "body",
    [
        {},  # title is required
        {"title": ""},  # and not blank
        {"title": "x", "nonsense": 1},  # unknown fields are refused, not dropped
    ],
)
async def test_create_todo_with_an_invalid_body_is_unprocessable(
    client: AsyncClient, body: dict[str, object]
) -> None:
    """AC7: a bad body is a 422 naming the field, never a silent default."""
    response = await client.post("/api/v1/todos", json=body)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["errors"]
