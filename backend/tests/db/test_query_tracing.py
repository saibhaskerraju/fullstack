"""Database queries in the trace: which one was slow, never whose data it was."""

import json

import pytest

from tests.app_insights import TRACE_ID, Item, items_sent, of_type

PERSONAL = "someone@example.com"
# A query that works, then one whose Postgres error quotes the value. The route
# handles that error, as a service does for "this already exists".
ROUTE = f"""
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from app.db import engine
@app.get("/probe")
async def probe():
    value = {{"v": "{PERSONAL}"}}
    async with engine.connect() as connection:
        await connection.execute(text("SELECT CAST(:v AS text)"), value)
        try:
            await connection.execute(text("SELECT CAST(:v AS int)"), value)
        except DBAPIError:
            return "handled"
"""


@pytest.fixture(scope="module")
def sent() -> list[Item]:
    """Everything sent for one request that runs the two queries above."""
    return items_sent("/probe", ROUTE)


@pytest.fixture(scope="module")
def queries(sent: list[Item]) -> list[Item]:
    """The two queries, in the order they ran."""
    return [q for q in of_type(sent, "RemoteDependency") if "CAST" in json.dumps(q)]


def test_queries_are_part_of_the_requests_trace(
    sent: list[Item], queries: list[Item]
) -> None:
    [request] = of_type(sent, "Request")

    assert len(queries) == 2
    for query in queries:
        assert query["tags"]["ai.operation.id"] == TRACE_ID
        assert (
            query["tags"]["ai.operation.parentId"] == request["data"]["baseData"]["id"]
        )
        assert query["tags"]["ai.cloud.role"] == "shop.backend"


def test_a_query_shows_its_sql_and_whether_it_worked(queries: list[Item]) -> None:
    worked, failed = (query["data"]["baseData"] for query in queries)

    assert worked["type"] == "postgresql"
    assert worked["data"].startswith("SELECT CAST(")
    assert worked["success"] is True
    assert failed["success"] is False


def test_nothing_sent_carries_the_value(sent: list[Item]) -> None:
    assert PERSONAL not in json.dumps(sent)
