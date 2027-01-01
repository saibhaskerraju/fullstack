"""Worked example, removed by `task init`: a resource's request and response shapes.

Three models per resource, as ``backend/CLAUDE.md`` says: ``<Thing>Create`` for
the body of a create, ``<Thing>Update`` with every field optional for a partial
update, and ``<Thing>Read`` for what goes back.

Request models forbid unknown fields, so a typo in a client is a 422 rather
than a value silently dropped.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

TITLE_MAX = 200


class TodoCreate(BaseModel):
    """Body of ``POST /api/v1/todos``."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=TITLE_MAX)
    done: bool = False


class TodoUpdate(BaseModel):
    """Body of ``PATCH /api/v1/todos/{todo_id}``; every field is optional."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=TITLE_MAX)
    done: bool | None = None


class TodoRead(BaseModel):
    """One todo as the API returns it."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    done: bool
    created_at: datetime
    updated_at: datetime
