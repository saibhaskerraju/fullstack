"""Readiness probe: the database answers."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session

router = APIRouter(prefix="/api/health", tags=["health"])


class DatabaseHealthResponse(BaseModel):
    """Readiness probe body."""

    database: str


@router.get("/db")
async def get_database_health(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> DatabaseHealthResponse:
    """Readiness: the database answers a trivial query."""
    await session.execute(text("SELECT 1"))
    return DatabaseHealthResponse(database="ok")
