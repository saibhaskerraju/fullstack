"""Liveness probe, outside the versioned API."""

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/health", tags=["health"])


class HealthResponse(BaseModel):
    """Liveness probe body."""

    message: str


@router.get("")
async def get_health() -> HealthResponse:
    """Liveness: the process is up. Used by the compose healthcheck."""
    return HealthResponse(message="OK, I am healthy")
