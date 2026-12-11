"""Shared API shapes: RFC 9457 problem details and offset pagination."""

from typing import Annotated

from fastapi import Query
from pydantic import BaseModel, Field

MAX_PAGE_SIZE = 100


class Problem(BaseModel):
    """RFC 9457 problem details, returned as application/problem+json."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    errors: list[dict[str, object]] | None = None


class PageParams(BaseModel):
    """Query parameters every list endpoint accepts."""

    limit: int = Field(default=20, ge=1, le=MAX_PAGE_SIZE)
    offset: int = Field(default=0, ge=0)


PageQuery = Annotated[PageParams, Query()]


class Page[T](BaseModel):
    """One page of a list endpoint's results."""

    items: list[T]
    total: int
    limit: int
    offset: int
