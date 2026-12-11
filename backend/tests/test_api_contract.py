"""API conventions every route must follow, checked on the generated OpenAPI."""

from app.main import app

ALLOWED_PREFIXES = ("/api/v1/", "/api/health")


def _operations() -> list[tuple[str, dict[str, object]]]:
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
