"""A stand-in for Application Insights, to test what the backend really sends."""

import gzip
import json
import os
import subprocess
import sys
import threading
from collections.abc import Generator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, override

BACKEND = Path(__file__).resolve().parents[1]
TRACE_ID, BROWSER_SPAN_ID = "a" * 32, "b" * 16
IDENTITY = {
    "OTEL_SERVICE_NAMESPACE": "shop",
    "OTEL_SERVICE_NAME": "backend",
    "OTEL_SERVICE_INSTANCE_ID": "replica-1",
    "ENV_MODE": "test",
}
# Runs in its own process: OpenTelemetry can be configured only once in each.
CALL_THE_APP = """
import asyncio
from httpx import ASGITransport, AsyncClient
from app.main import app
{setup}
async def call():
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.get({path!r}, headers={{"traceparent": {traceparent!r}}})
asyncio.run(call())
"""

type Item = dict[str, Any]


class _Ingestion(BaseHTTPRequestHandler):
    """Accepts every item the exporter posts and keeps it on the server."""

    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
        items = json.loads(body)
        # Live metrics posts to the same address, without "data".
        found = [i for i in items if "data" in i] if isinstance(items, list) else []
        self.server.items += found  # ty: ignore[missing-attribute]
        count = len(items)
        answer = {"itemsReceived": count, "itemsAccepted": count, "errors": []}
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(answer).encode())

    @override
    def log_message(self, format: str, *args: object) -> None:
        """Keep the test output quiet."""


@contextmanager
def _ingestion() -> Generator[tuple[str, list[Item]]]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Ingestion)
    items: list[Item] = []
    server.items = items  # ty: ignore[missing-attribute]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/", items
    finally:
        server.shutdown()
        server.server_close()


def items_sent(path: str, setup: str = "", log_level: str = "INFO") -> list[Item]:
    """Everything the backend sends for one GET that continues a browser's trace."""
    code = CALL_THE_APP.format(
        setup=setup, path=path, traceparent=f"00-{TRACE_ID}-{BROWSER_SPAN_ID}-01"
    )
    with _ingestion() as (address, items):
        connection = (
            "InstrumentationKey=00000000-0000-0000-0000-000000000000;"
            f"IngestionEndpoint={address};LiveEndpoint={address}"
        )
        env = os.environ | IDENTITY | {"LOG_LEVEL": log_level}
        env["APPLICATIONINSIGHTS_CONNECTION_STRING"] = connection
        env["APPLICATIONINSIGHTS_STATSBEAT_DISABLED_ALL"] = "true"
        env["OTEL_TRACES_SAMPLER"] = "always_on"  # the default drops some traces
        env["NO_PROXY"] = env["no_proxy"] = "*"
        command = [sys.executable, "-c", code]
        subprocess.run(command, cwd=BACKEND, env=env, check=True, timeout=60)
    return items


def of_type(items: list[Item], kind: str) -> list[Item]:
    """The items of one type: Request, RemoteDependency, Message or Exception."""
    return [item for item in items if item["data"]["baseType"] == f"{kind}Data"]
