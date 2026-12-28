"""Settings read from environment variables.

Required variables raise at import, so a misconfigured container fails at
startup instead of on the first request.
"""

import logging
import os
import socket


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or value == "":
        raise RuntimeError(f"Environment variable {name} is not set")
    return value


def _optional_env(name: str) -> str | None:
    return os.getenv(name) or None


# The names the frontend takes too (lib/log.ts).
LOG_LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
}


def _log_level(name: str) -> int:
    value = os.getenv(name) or "INFO"
    try:
        return LOG_LEVELS[value.upper()]
    except KeyError:
        raise RuntimeError(
            f"{name} is {value!r}; use DEBUG, INFO, WARNING or ERROR"
        ) from None


ENV_MODE = _require_env("ENV_MODE")
# Optional: INFO unless set.
LOG_LEVEL = _log_level("LOG_LEVEL")
PORT = int(_require_env("PORT"))
HOST = _require_env("HOST")

# Optional: telemetry stays off until a connection string is set.
APPLICATIONINSIGHTS_CONNECTION_STRING = _optional_env(
    "APPLICATIONINSIGHTS_CONNECTION_STRING"
)
OTEL_SERVICE_NAMESPACE = _require_env("OTEL_SERVICE_NAMESPACE")
OTEL_SERVICE_NAME = _require_env("OTEL_SERVICE_NAME")
# Optional: empty falls back to the container hostname.
OTEL_SERVICE_INSTANCE_ID = _optional_env("OTEL_SERVICE_INSTANCE_ID") or (
    socket.gethostname()
)

# >>> layer:db
# SQLAlchemy URL: postgresql+psycopg://<user>:<password>@<host>:5432/<db>
DATABASE_URL = _require_env("DATABASE_URL")
# <<< layer:db
