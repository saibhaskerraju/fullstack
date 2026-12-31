"""Conventions every Bruno request must follow (ADR-008, ADR-009).

A collection-level test script would cover a request added later without it
being touched, but `usebruno/cli` does not honour one in the OpenCollection YAML
format: a script at the collection root (as ``runtime.scripts``, as a
``scripts`` list and as a ``tests`` string) and one in ``folder.yml`` were each
measured and none ran. So the conventions are per request, and this is what
keeps a new request from quietly skipping them.

Text checks, not parsed YAML: pre-commit's ``check yaml`` already proves the
files parse, and the backend does not depend on a YAML parser.
"""

from pathlib import Path

COLLECTION = Path(__file__).resolve().parents[2] / "bruno"
NOT_REQUESTS = {"folder.yml", "opencollection.yml"}


def _requests() -> list[Path]:
    """Every request file in the collection, environments excluded."""
    return sorted(
        path
        for path in COLLECTION.rglob("*.yml")
        if path.name not in NOT_REQUESTS and "environments" not in path.parts
    )


def test_the_collection_has_requests() -> None:
    """A vacuous pass here would hide every check below it."""
    assert _requests()


def test_every_request_asserts_something() -> None:
    """A request with no assertions passes as long as it got a response."""
    for path in _requests():
        text = path.read_text(encoding="utf-8")
        has_checks = "assertions:" in text or "type: tests" in text

        assert has_checks, f"{path.name} asserts nothing"


def test_every_request_has_a_response_time_tripwire() -> None:
    """ADR-009: a loose per-request ceiling, inside the gate that already runs."""
    for path in _requests():
        text = path.read_text(encoding="utf-8")

        assert "res.responseTime" in text, f"{path.name} has no responseTime assertion"
        assert "{{max_response_ms}}" in text, (
            f"{path.name} hard-codes its ceiling; use the environment variable"
        )
