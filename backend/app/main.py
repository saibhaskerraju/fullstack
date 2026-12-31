"""FastAPI application: routers, problem-details errors and telemetry."""

import importlib
import logging
import pkgutil
from http import HTTPStatus
from typing import Any

import uvicorn
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from fastapi.routing import APIRoute

from app import errors, routers, settings, telemetry
from app.schemas.common import PROBLEM_MEDIA_TYPE, Problem

logger = logging.getLogger(__name__)

TITLE = "fullstack"
PROBLEM_REF = {"$ref": f"#/components/schemas/{Problem.__name__}"}


def _operation_id(route: APIRoute) -> str:
    """Use the handler's name as the OpenAPI operationId (stable client names)."""
    return route.name


async def read_root() -> dict[str, str]:
    """Hello message outside /api; traced, unlike the health probes."""
    logger.info("root request received")
    return {"message": "Hello, FastAPI!"}


def _include_routers(app: FastAPI) -> None:
    """Include the ``router`` of every module in app.routers, in name order."""
    modules = sorted(pkgutil.iter_modules(routers.__path__), key=lambda m: m.name)
    for module_info in modules:
        module = importlib.import_module(f"{routers.__name__}.{module_info.name}")
        app.include_router(module.router)


def _as_problem_details(schema: dict[str, Any]) -> dict[str, Any]:
    """Document every error as what ``app.errors`` actually returns.

    FastAPI describes a 422 with its own ``HTTPValidationError`` as plain JSON,
    and renders a declared ``model`` as plain JSON too. Every error this app
    returns is RFC 9457 problem details, so left alone the contract would
    promise clients a body and a media type they never receive.
    """
    for methods in schema.get("paths", {}).values():
        for operation in methods.values():
            for status, response in operation.get("responses", {}).items():
                if status.isdigit() and int(status) >= HTTPStatus.BAD_REQUEST:
                    response["content"] = {PROBLEM_MEDIA_TYPE: {"schema": PROBLEM_REF}}
    return schema


def _openapi(app: FastAPI) -> dict[str, Any]:
    """The app's OpenAPI document, cached, with the error shapes corrected."""
    if app.openapi_schema is None:
        app.openapi_schema = _as_problem_details(
            get_openapi(title=app.title, version=app.version, routes=app.routes)
        )
    return app.openapi_schema


def create_app() -> FastAPI:
    """Build the application with every router and error handler registered."""
    app = FastAPI(title=TITLE, generate_unique_id_function=_operation_id)
    telemetry.setup(app)
    errors.install(app)
    app.add_api_route("/", read_root, methods=["GET"], include_in_schema=False)
    _include_routers(app)
    app.openapi = lambda: _openapi(app)
    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
