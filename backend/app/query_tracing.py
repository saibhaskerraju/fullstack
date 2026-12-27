"""One span for each database query, with the SQL text but never its values.

Written with SQLAlchemy's events because the OpenTelemetry packages do not fit:
the SQLAlchemy one does not support 2.1, and the psycopg one exports Postgres's
error text, which quotes the value that was refused.
"""

from opentelemetry import trace
from opentelemetry.trace import SpanKind, StatusCode
from sqlalchemy import event
from sqlalchemy.engine import Connection, ExceptionContext, ExecutionContext
from sqlalchemy.ext.asyncio import AsyncEngine

tracer = trace.get_tracer(__name__)
SPAN = "query_tracing_span"


def _start(
    connection: Connection,
    _cursor: object,
    statement: str,
    _parameters: object,
    context: ExecutionContext,
    _executemany: bool,
) -> None:
    url = connection.engine.url
    span = tracer.start_span(
        (statement.split(maxsplit=1) or ["QUERY"])[0].upper(),
        kind=SpanKind.CLIENT,
        attributes={
            "db.system": "postgresql",
            "db.name": url.database or "",
            "net.peer.name": url.host or "",
            "db.statement": statement,
        },
    )
    setattr(context, SPAN, span)


def _end(
    _connection: Connection,
    _cursor: object,
    _statement: str,
    _parameters: object,
    context: ExecutionContext,
    _executemany: bool,
) -> None:
    getattr(context, SPAN).end()


def _fail(error: ExceptionContext) -> None:
    span = getattr(error.execution_context, SPAN, None)
    if span is not None:
        # The type only: the message can quote what the user typed.
        name = type(error.original_exception).__name__
        span.set_status(StatusCode.ERROR, name)
        span.set_attribute("error.type", name)
        span.end()


def install(engine: AsyncEngine) -> None:
    """Trace every query this engine runs, once telemetry is set up."""
    event.listen(engine.sync_engine, "before_cursor_execute", _start)
    event.listen(engine.sync_engine, "after_cursor_execute", _end)
    event.listen(engine.sync_engine, "handle_error", _fail)
