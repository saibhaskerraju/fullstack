"""Application Insights export via the Azure Monitor OpenTelemetry distro.

Auto-instrumentation covers the request span (with W3C traceparent extraction),
outbound httpx/requests calls and stdlib logging. Stage-level spans inside the
request handling are added where needed with ``tracer.start_as_current_span``.

Telemetry is optional: with no ``APPLICATIONINSIGHTS_CONNECTION_STRING`` the
log prefix is still applied, but nothing is exported.
"""

import logging
import sys
from typing import override

from azure.monitor.opentelemetry import configure_azure_monitor
from fastapi import FastAPI
from opentelemetry.context import Context
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import Span, SpanProcessor
from uvicorn.logging import AccessFormatter, DefaultFormatter

from app import settings

LOG_PREFIX = "[Backend] "
ENVIRONMENT_ATTRIBUTE = "deployment.environment"
HEALTH_URL = "/api/health"

_ACCESS_FORMAT = (
    f'%(levelprefix)s {LOG_PREFIX}%(client_addr)s - "%(request_line)s" %(status_code)s'
)


class EnvironmentSpanProcessor(SpanProcessor):
    """Stamps deployment.environment on every span.

    App Insights only promotes service.* resource attributes to columns, so the
    environment has to travel as a span attribute to reach customDimensions.
    """

    @override
    def on_start(self, span: Span, parent_context: Context | None = None) -> None:
        span.set_attribute(ENVIRONMENT_ATTRIBUTE, settings.ENV_MODE)


def _resource() -> Resource:
    return Resource.create(
        {
            "service.namespace": settings.OTEL_SERVICE_NAMESPACE,
            "service.name": settings.OTEL_SERVICE_NAME,
            "service.instance.id": settings.OTEL_SERVICE_INSTANCE_ID,
        }
    )


def _configure_logging() -> None:
    default_factory = logging.getLogRecordFactory()

    def factory(*args, **kwargs) -> logging.LogRecord:
        record = default_factory(*args, **kwargs)
        if not str(record.msg).startswith(LOG_PREFIX):
            record.msg = f"{LOG_PREFIX}{record.msg}"
        record.__dict__[ENVIRONMENT_ATTRIBUTE] = settings.ENV_MODE
        return record

    logging.setLogRecordFactory(factory)

    for handler in logging.getLogger("uvicorn.access").handlers:
        use_colors = getattr(handler.formatter, "use_colors", None)
        handler.setFormatter(AccessFormatter(_ACCESS_FORMAT, use_colors=use_colors))

    root = logging.getLogger()
    root.setLevel(settings.LOG_LEVEL)
    if not any(isinstance(h, logging.StreamHandler) for h in root.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(DefaultFormatter("%(levelprefix)s %(message)s"))
        root.addHandler(handler)

    # The exporter logs its own work; never let it below WARNING.
    logging.getLogger("azure").setLevel(max(logging.WARNING, settings.LOG_LEVEL))


def setup(app: FastAPI) -> None:
    """Configure logging; export to App Insights when a connection string is set."""
    _configure_logging()
    if settings.APPLICATIONINSIGHTS_CONNECTION_STRING is None:
        logging.getLogger(__name__).warning(
            "App Insights disabled: APPLICATIONINSIGHTS_CONNECTION_STRING is not set"
        )
        return
    configure_azure_monitor(
        connection_string=settings.APPLICATIONINSIGHTS_CONNECTION_STRING,
        resource=_resource(),
        span_processors=[EnvironmentSpanProcessor()],
    )
    FastAPIInstrumentor.instrument_app(app, excluded_urls=HEALTH_URL)
