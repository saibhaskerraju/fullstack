"""Shared API shapes: RFC 9457 problem details and offset pagination."""

from http import HTTPStatus
from typing import Annotated, Any

from fastapi import Query
from pydantic import BaseModel, Field

MAX_PAGE_SIZE = 100
PROBLEM_MEDIA_TYPE = "application/problem+json"


class Problem(BaseModel):
    """RFC 9457 problem details, returned as application/problem+json."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    errors: list[dict[str, object]] | None = None


def problems(*statuses: HTTPStatus) -> dict[int | str, dict[str, Any]]:
    """OpenAPI ``responses`` for the errors a route can return.

    Without this a generated client sees only the success shape. Pass it to the
    decorator: ``@router.get("/{id}", responses=problems(HTTPStatus.NOT_FOUND))``.
    Naming ``Problem`` here is what puts it in the document's components; the
    media type is set for every error at once in ``app.main``.
    """
    return {
        int(status): {"model": Problem, "description": status.phrase}
        for status in statuses
    }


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
