"""Worked example, removed by `task init`: a resource's queries.

SQLAlchemy only. No transactions, no business rules, no HTTP: the service owns
those (``backend/CLAUDE.md``).
"""

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.todos import Todo


async def count(session: AsyncSession) -> int:
    """How many todos there are, for the page's ``total``."""
    result = await session.execute(select(func.count()).select_from(Todo))
    return result.scalar_one()


async def list_page(session: AsyncSession, limit: int, offset: int) -> list[Todo]:
    """One page of todos, newest first, with a stable tie-break."""
    result = await session.execute(
        select(Todo)
        .order_by(Todo.created_at.desc(), Todo.id)
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars())


async def get(session: AsyncSession, todo_id: uuid.UUID) -> Todo | None:
    """One todo, or None when no row has that id."""
    return await session.get(Todo, todo_id)


def add(session: AsyncSession, todo: Todo) -> None:
    """Stage a new todo; the service's transaction commits it."""
    session.add(todo)


async def remove(session: AsyncSession, todo_id: uuid.UUID) -> int:
    """Delete one todo and say how many rows that was.

    RETURNING rather than ``rowcount``: one round trip, and the count is typed.
    """
    result = await session.execute(
        delete(Todo).where(Todo.id == todo_id).returning(Todo.id)
    )
    return len(result.scalars().all())
