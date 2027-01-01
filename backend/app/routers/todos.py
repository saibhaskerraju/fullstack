"""Worked example, removed by `task init`: a resource's five endpoints.

The REST conventions every resource follows (ADR-005):

| Method | Path | Returns |
|---|---|---|
| GET | /api/v1/todos | 200, ``Page[TodoRead]`` |
| POST | /api/v1/todos | 201, ``TodoRead``, with a ``Location`` header |
| GET | /api/v1/todos/{todo_id} | 200, ``TodoRead``; 404 |
| PATCH | /api/v1/todos/{todo_id} | 200, ``TodoRead``; 404, 409 |
| DELETE | /api/v1/todos/{todo_id} | 204, no body; 404 |

Handlers are thin: they pass the session on and return a schema. The service
raises; nothing here builds an error response.
"""

import uuid
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.schemas.common import Page, PageQuery, problems
from app.schemas.todos import TodoCreate, TodoRead, TodoUpdate
from app.services import todos as service

router = APIRouter(prefix="/api/v1/todos", tags=["todos"])

Session = Annotated[AsyncSession, Depends(get_session)]


@router.get("")
async def list_todos(session: Session, params: PageQuery) -> Page[TodoRead]:
    """One page of todos, newest first."""
    return await service.list_todos(session, params.limit, params.offset)


@router.post(
    "",
    status_code=HTTPStatus.CREATED,
    responses=problems(HTTPStatus.CONFLICT),
)
async def create_todo(
    session: Session, data: TodoCreate, response: Response
) -> TodoRead:
    """Create a todo and point at it with ``Location``."""
    todo = await service.create_todo(session, data)
    response.headers["Location"] = f"{router.prefix}/{todo.id}"
    return todo


@router.get("/{todo_id}", responses=problems(HTTPStatus.NOT_FOUND))
async def get_todo(session: Session, todo_id: uuid.UUID) -> TodoRead:
    """One todo by id."""
    return await service.get_todo(session, todo_id)


@router.patch(
    "/{todo_id}",
    responses=problems(HTTPStatus.NOT_FOUND, HTTPStatus.CONFLICT),
)
async def update_todo(
    session: Session, todo_id: uuid.UUID, data: TodoUpdate
) -> TodoRead:
    """Change only the fields the body names."""
    return await service.update_todo(session, todo_id, data)


@router.delete(
    "/{todo_id}",
    status_code=HTTPStatus.NO_CONTENT,
    responses=problems(HTTPStatus.NOT_FOUND),
)
async def delete_todo(session: Session, todo_id: uuid.UUID) -> None:
    """Remove a todo. No body, by RFC 9110."""
    await service.delete_todo(session, todo_id)
