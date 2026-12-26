"""FastAPI application: routers, problem-details errors and telemetry."""

import importlib
import logging
import pkgutil

import uvicorn
from fastapi import FastAPI
from fastapi.routing import APIRoute

from app import errors, routers, settings, telemetry

logger = logging.getLogger(__name__)

TITLE = "fullstack"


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


def create_app() -> FastAPI:
    """Build the application with every router and error handler registered."""
    app = FastAPI(title=TITLE, generate_unique_id_function=_operation_id)
    telemetry.setup(app)
    errors.install(app)
    app.add_api_route("/", read_root, methods=["GET"], include_in_schema=False)
    _include_routers(app)
    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
