"""Async SQLAlchemy engine and sessions for the Flyway-managed Postgres schema.

Flyway owns the schema: never call ``Base.metadata.create_all`` and never
generate migrations from models.
"""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app import settings


class Base(DeclarativeBase):
    """Base class for ORM models mapped onto Flyway-created tables."""


engine: AsyncEngine = create_async_engine(settings.DATABASE_URL, pool_pre_ping=True)
session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session per request; services own the transaction."""
    async with session_factory() as session:
        yield session
