"""Async SQLAlchemy engine and sessions for the Flyway-managed Postgres schema.

Flyway owns the schema: never call ``Base.metadata.create_all`` and never
generate migrations from models.
"""

import uuid
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Annotated

from sqlalchemy import DateTime, Uuid, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, mapped_column

from app import query_tracing, settings

# The columns db/CLAUDE.md gives every table, as reusable annotations. Declared
# this way (``id: Mapped[UuidPk]``) rather than assigned
# (``id: Mapped[uuid.UUID] = mapped_column(...)``) because mapped_column()
# returns MappedColumn[Any], which `ty` rejects as an unsound assignment.
UuidPk = Annotated[
    uuid.UUID,
    mapped_column(primary_key=True, server_default=text("gen_random_uuid()")),
]
CreatedAt = Annotated[datetime, mapped_column(server_default=text("now()"))]
UpdatedAt = Annotated[datetime, mapped_column(server_default=text("now()"))]


class Base(DeclarativeBase):
    """Base class for ORM models mapped onto Flyway-created tables.

    ``type_annotation_map`` makes the conventions in ``db/CLAUDE.md`` the
    default, so a model writes ``Mapped[datetime]`` and gets ``timestamptz``.
    Spelling the column type out in each ``mapped_column`` would widen it to
    ``Any`` and lose the type checker's help.
    """

    type_annotation_map = {
        datetime: DateTime(timezone=True),
        uuid.UUID: Uuid(as_uuid=True),
    }


engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    hide_parameters=True,  # keeps query values out of error messages and logs
)
query_tracing.install(engine)
session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session per request; services own the transaction."""
    async with session_factory() as session:
        yield session
