"""API conventions every route must follow, checked on the generated OpenAPI."""

from http import HTTPStatus
from typing import Any

from app.main import app
from app.schemas.common import PROBLEM_MEDIA_TYPE

ALLOWED_PREFIXES = ("/api/v1/", "/api/health")
PROBLEM_REF = "#/components/schemas/Problem"


def _operations() -> list[tuple[str, dict[str, Any]]]:
    schema = app.openapi()
    return [
        (path, operation)
        for path, methods in schema["paths"].items()
        for operation in methods.values()
    ]


def test_every_route_is_under_api_v1_or_health() -> None:
    for path, _ in _operations():
        assert path.startswith(ALLOWED_PREFIXES), path


def test_operation_ids_are_unique() -> None:
    ids = [operation["operationId"] for _, operation in _operations()]

    assert len(ids) == len(set(ids))


def _error_responses() -> list[tuple[str, str, dict[str, Any]]]:
    """Every documented response whose status is an error (ADR-005)."""
    return [
        (operation["operationId"], status, body)
        for _, operation in _operations()
        for status, body in operation["responses"].items()
        if status.isdigit() and int(status) >= HTTPStatus.BAD_REQUEST
    ]


def test_every_error_is_documented_as_problem_details() -> None:
    """A client is promised exactly the body app/errors.py returns."""
    wrong = {
        f"{operation_id} {status}": body.get("content")
        for operation_id, status, body in _error_responses()
        if list(body.get("content", {})) != [PROBLEM_MEDIA_TYPE]
        or body["content"][PROBLEM_MEDIA_TYPE]["schema"]["$ref"] != PROBLEM_REF
    }

    assert wrong == {}


def test_a_route_with_a_body_documents_its_validation_error() -> None:
    """FastAPI's own 422 shape is replaced, not left alongside ours.

    Names every route that misses it. A new app has no route with a body yet.
    """
    invalid = str(int(HTTPStatus.UNPROCESSABLE_ENTITY))
    undocumented = [
        operation["operationId"]
        for _, operation in _operations()
        if "requestBody" in operation and invalid not in operation["responses"]
    ]

    assert undocumented == []
    assert "HTTPValidationError" not in str(app.openapi()["paths"])
