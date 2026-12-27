"""Distributed tracing as Application Insights receives it (ADR-001)."""

import pytest

from tests.app_insights import BROWSER_SPAN_ID, TRACE_ID, Item, items_sent, of_type


@pytest.fixture(scope="module")
def sent() -> list[Item]:
    """What the backend sends for one call to ``/``, which also logs a line."""
    return items_sent("/")


def test_the_request_continues_the_browsers_trace(sent: list[Item]) -> None:
    [request] = of_type(sent, "Request")

    assert request["tags"]["ai.operation.id"] == TRACE_ID
    assert request["tags"]["ai.operation.parentId"] == BROWSER_SPAN_ID


def test_the_log_line_belongs_to_the_request(sent: list[Item]) -> None:
    [request] = of_type(sent, "Request")
    [line] = [
        item
        for item in of_type(sent, "Message")
        if item["data"]["baseData"]["message"] == "[Backend] root request received"
    ]

    assert line["tags"]["ai.operation.id"] == TRACE_ID
    assert line["tags"]["ai.operation.parentId"] == request["data"]["baseData"]["id"]


@pytest.mark.parametrize("kind", ["Request", "Message"])
def test_every_item_names_the_service_from_the_otel_variables(
    sent: list[Item], kind: str
) -> None:
    items = of_type(sent, kind)

    assert items
    for item in items:
        properties = item["data"]["baseData"]["properties"]
        assert item["tags"]["ai.cloud.role"] == "shop.backend"
        assert item["tags"]["ai.cloud.roleInstance"] == "replica-1"
        assert properties["deployment.environment"] == "test"


def test_health_probes_are_not_recorded_as_requests() -> None:
    assert of_type(items_sent("/api/health"), "Request") == []
