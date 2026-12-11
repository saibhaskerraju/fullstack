"""The ORM models match the tables Flyway created, column for column."""

import pytest
from sqlalchemy import Connection, inspect
from sqlalchemy.ext.asyncio import AsyncConnection

import app.models  # noqa: F401  (registers every model on Base.metadata)
from app.db import Base

pytestmark = pytest.mark.anyio

FLYWAY_HISTORY_TABLE = "flyway_schema_history"


def _database_columns(sync_connection: Connection) -> dict[str, dict[str, bool]]:
    inspector = inspect(sync_connection)
    return {
        table: {c["name"]: c["nullable"] for c in inspector.get_columns(table)}
        for table in inspector.get_table_names()
        if table != FLYWAY_HISTORY_TABLE
    }


def _model_columns() -> dict[str, dict[str, bool]]:
    return {
        table.name: {column.name: bool(column.nullable) for column in table.columns}
        for table in Base.metadata.sorted_tables
    }


async def test_models_match_migrated_schema(connection: AsyncConnection) -> None:
    database = await connection.run_sync(_database_columns)

    assert _model_columns() == database
