"""Worked example, removed by `task init`: a resource's business rules.

The service owns the transaction, maps database errors to ``app.errors`` and
logs each write after the commit with the id only — never the user's text
(ADR-001). Routers call this; this calls the repository.
"""

import logging
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ConflictError, NotFoundError
from app.models.todos import Todo
from app.repositories import todos as repository
from app.schemas.common import Page
from app.schemas.todos import TodoCreate, TodoRead, TodoUpdate

logger = logging.getLogger(__name__)


async def list_todos(session: AsyncSession, limit: int, offset: int) -> Page[TodoRead]:
    """One page of todos, with the total so a client can page through."""
    rows = await repository.list_page(session, limit, offset)
    total = await repository.count(session)
    logger.debug("todos listed count=%s total=%s", len(rows), total)
    return Page[TodoRead](
        items=[TodoRead.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


async def get_todo(session: AsyncSession, todo_id: uuid.UUID) -> TodoRead:
    """One todo, or ``NotFoundError`` when no row has that id."""
    row = await repository.get(session, todo_id)
    if row is None:
        raise NotFoundError(f"No todo with id {todo_id}")
    return TodoRead.model_validate(row)


async def create_todo(session: AsyncSession, data: TodoCreate) -> TodoRead:
    """Add a todo; a duplicate title is a conflict, not a 500."""
    todo = Todo(title=data.title, done=data.done)
    try:
        async with session.begin():
            repository.add(session, todo)
    except IntegrityError as error:
        raise ConflictError("A todo with that title already exists") from error
    logger.info("todo created id=%s", todo.id)
    return TodoRead.model_validate(todo)


async def update_todo(
    session: AsyncSession, todo_id: uuid.UUID, data: TodoUpdate
) -> TodoRead:
    """Change the fields the body names and leave the rest alone."""
    changes = data.model_dump(exclude_unset=True)
    try:
        async with session.begin():
            todo = await repository.get(session, todo_id)
            if todo is None:
                raise NotFoundError(f"No todo with id {todo_id}")
            for field, value in changes.items():
                setattr(todo, field, value)
    except IntegrityError as error:
        raise ConflictError("A todo with that title already exists") from error
    logger.info("todo updated id=%s fields=%s", todo_id, sorted(changes))
    return TodoRead.model_validate(todo)


async def delete_todo(session: AsyncSession, todo_id: uuid.UUID) -> None:
    """Remove a todo, or ``NotFoundError`` when it was not there."""
    async with session.begin():
        removed = await repository.remove(session, todo_id)
    if removed == 0:
        raise NotFoundError(f"No todo with id {todo_id}")
    logger.info("todo deleted id=%s", todo_id)
