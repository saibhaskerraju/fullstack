"""Worked example, removed by `task init`: an ORM model for a Flyway table.

Mapped onto what ``db/migrations/V002__create_todos.sql`` creates. The columns
must match that migration exactly; ``tests/db/test_schema_drift.py`` fails if
they drift.

Columns are *declared*, not assigned: ``id: Mapped[UuidPk]``, never
``id: Mapped[uuid.UUID] = mapped_column(...)``. ``mapped_column()`` returns
``MappedColumn[Any]``, and assigning that to a precise annotation is the
unsound assignment ``ty`` refuses. Anything a column needs goes in an
``Annotated`` alias — the shared ones live in ``app/db.py``, and the types come
from ``Base.type_annotation_map`` there, so ``datetime`` is ``timestamptz``.
"""

from typing import Annotated

from sqlalchemy import CheckConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, CreatedAt, UpdatedAt, UuidPk

UniqueTitle = Annotated[str, mapped_column(unique=True)]
DoneFlag = Annotated[bool, mapped_column(server_default=text("false"))]


class Todo(Base):
    """One row of ``todos``."""

    __tablename__ = "todos"
    __table_args__ = (
        CheckConstraint("btrim(title) <> ''", name="todos_title_not_blank"),
    )

    id: Mapped[UuidPk]
    title: Mapped[UniqueTitle]
    done: Mapped[DoneFlag]
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]
