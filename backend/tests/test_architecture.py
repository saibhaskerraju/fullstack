"""The layering in backend/CLAUDE.md: router -> service -> repository."""

import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app"
# What each layer may not import, unless ALLOWED names it.
FORBIDDEN = {
    "routers": ("app.repositories", "app.models", "sqlalchemy"),
    "services": ("app.routers", "fastapi", "starlette", "sqlalchemy"),
    "repositories": ("app.routers", "app.services", "fastapi", "starlette"),
    "schemas": ("app.routers", "app.services", "app.repositories", "sqlalchemy"),
    "models": ("app.routers", "app.services", "app.repositories", "app.schemas"),
}
# Routers and services hold a session; only repositories build queries.
ALLOWED = {
    "routers": ("sqlalchemy.ext.asyncio",),
    "services": ("sqlalchemy.ext.asyncio", "sqlalchemy.exc"),
}
# The readiness probe asks the database for nothing but an answer.
EXEMPT = {"routers/database_health.py"}


def _imports(source: str, package: str) -> set[str]:
    """Every module a file imports; ``from app import x`` counts as ``app.x``."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            parents = package.split(".")[: -node.level + 1 or None]
            base = (
                ".".join([*parents, node.module or ""]) if node.level else node.module
            )
            found |= {f"{base}.{alias.name}".replace("..", ".") for alias in node.names}
    return found


def _within(module: str, packages: tuple[str, ...]) -> bool:
    return any(module == p or module.startswith(f"{p}.") for p in packages)


def _violations(layer: str, source: str) -> list[str]:
    return sorted(
        module
        for module in _imports(source, f"app.{layer}")
        if _within(module, FORBIDDEN[layer])
        and not _within(module, ALLOWED.get(layer, ()))
    )


@pytest.mark.parametrize("layer", FORBIDDEN)
def test_layer_imports_only_what_it_may(layer: str) -> None:
    """Move the code to the layer it belongs to; do not change this test."""
    found = {
        str(path.relative_to(APP)): bad
        for path in sorted((APP / layer).rglob("*.py"))
        if path.relative_to(APP).as_posix() not in EXEMPT
        and (bad := _violations(layer, path.read_text(encoding="utf-8")))
    }
    assert found == {}


def _writes_silently(source: str) -> bool:
    """A service that opens a transaction and never says what it did."""
    return ".begin()" in source and "logger.info(" not in source


def test_services_that_write_log_it() -> None:
    """After the commit: ``logger.info("todo created id=%s", todo.id)``."""
    found = [
        path.name
        for path in sorted((APP / "services").rglob("*.py"))
        if _writes_silently(path.read_text(encoding="utf-8"))
    ]
    assert found == []


def test_a_silent_write_is_found() -> None:
    write = "async with session.begin():\n    pass\n"
    assert _writes_silently(write)
    assert not _writes_silently(write + 'logger.info("todo created id=%s", 1)')
    assert not _writes_silently("return await repo.get(session)")


def test_only_errors_module_uses_http_exceptions() -> None:
    """Raise an AppError from app.errors instead of HTTPException."""
    found = [
        str(path.relative_to(APP))
        for path in sorted(APP.rglob("*.py"))
        if path != APP / "errors.py"
        and "HTTPException" in path.read_text(encoding="utf-8")
    ]
    assert found == []


@pytest.mark.parametrize(
    ("layer", "source", "expected"),
    [
        ("routers", "from sqlalchemy import select", ["sqlalchemy.select"]),
        ("routers", "from app import models", ["app.models"]),
        ("routers", "from ..repositories import todos", ["app.repositories.todos"]),
        ("routers", "from sqlalchemy.ext.asyncio import AsyncSession", []),
        ("services", "from fastapi import Depends", ["fastapi.Depends"]),
        ("services", "from sqlalchemy.exc import IntegrityError", []),
        ("repositories", "from sqlalchemy import select", []),
    ],
)
def test_violations_are_found(layer: str, source: str, expected: list[str]) -> None:
    """The rule itself works, so an empty result above means clean code."""
    assert _violations(layer, source) == expected
