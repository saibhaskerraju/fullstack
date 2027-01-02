# backend

FastAPI service. Python 3.12 and uv are managed inside Docker; nothing is
installed on the host.

## Layout

See [`CLAUDE.md`](CLAUDE.md) for where new code goes.

| Path | Purpose |
|---|---|
| `app/main.py` | `create_app()`: error handlers, telemetry, every router in `app/routers` |
| `app/routers/` | One module per resource, each exposing `router` |
| `app/schemas/`, `app/services/`, `app/repositories/`, `app/models/` | Pydantic shapes, business rules, queries, ORM models |
| `app/errors.py` | `AppError` subclasses and RFC 9457 problem-details handlers |
| `app/db.py` | Async SQLAlchemy engine, `Base`, `get_session` |
| `app/settings.py` | Reads env vars; raises at import if a required one is missing |
| `app/telemetry.py` | Azure Monitor OpenTelemetry setup (optional), FastAPI instrumentation, `[Backend]` log prefix |
| `scripts/export_openapi.py` | Writes `../contract/openapi.json` |
| `tests/`, `tests/db/` | pytest; `tests/db` runs against a Flyway-migrated Postgres |
| `uvicorn_config.py` | Production entrypoint |
| `pyproject.toml` | Dependencies and ruff / ty / bandit / pytest configuration |
| `.env` | Tracked template; copy to `.env.local` (gitignored) |

## Dev container

Open the repo in VS Code → **Dev Containers: Reopen in Container** →
`fullstack-backend`. It uses the `dev` stage of `Dockerfile` via
`compose-container.yml`, runs `uv sync --locked` on create, and sets the
interpreter to `.venv/bin/python`.

## Dependencies

Inside the dev container:

```sh
uv add <lib>
uv add --dev <lib>
uv remove <lib>
```

This updates `pyproject.toml` / `uv.lock` in the mounted workspace. Rebuild the
images afterwards with `task build-dev` from the repo root.

## Commands

Run inside the dev container from `/workspace/backend`. `make` lists targets.

| make | Runs | Notes |
|---|---|---|
| `run` | `uvicorn app.main:app --reload` | Sources `.env.local` first; `HOST`/`PORT` default to `0.0.0.0`/`8000`. Another file: `make run ENV_FILE=.env.other` |
| `lint` | `ruff check --no-fix .` | Rules `E F I B UP`. `--no-fix` because `fix = true` in `pyproject.toml` would otherwise rewrite on a plain check |
| `format` | `ruff check --fix .` then `ruff format .` | Rewrites files |
| `typecheck` | `ty check` | Every rule is an error |
| `test` | `pytest` | Needs `DATABASE_URL` pointing at a migrated database; from the repo root `task test` provides one |
| `openapi` | `python scripts/export_openapi.py` | Regenerates the API contract |
| `security` | `bandit -q -c pyproject.toml -r .` | `-c` is required for bandit to honour `[tool.bandit]` and skip `.venv` |
| `check` | lint → typecheck → security → `ruff format --check .` | All read-only gates; stops at first failure |

The same tools run as pre-commit hooks from the repo root.

## API

Resources live under `/api/v1/` (ADR-005); the health probes sit under
`/api/health`. Errors are RFC 9457 problem details. The frontend proxy forwards
`/api/*` unchanged.

| Route | Purpose |
|---|---|
| `GET /` | Hello message |
| `GET /api/health` | Liveness; compose healthcheck; excluded from tracing |
| `GET /api/health/db` | Readiness: the database answers |

OpenAPI UI: http://localhost:8000/docs

## Environment variables

All are required except `APPLICATIONINSIGHTS_CONNECTION_STRING`,
`OTEL_SERVICE_INSTANCE_ID` and `LOG_LEVEL`; `settings.py` fails at
import if a required one is missing or empty.

| Variable | Example | Purpose |
|---|---|---|
| `ENV_MODE` | `local` / `dev` / ... | Exported to App Insights as `deployment.environment`; a deployment sets its environment's name |
| `LOG_LEVEL` | `INFO` | Least serious log line to write and send: `DEBUG`, `INFO`, `WARNING` or `ERROR`. Empty means `INFO`; any other name stops the app at startup |
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8000` | Bind port |
| `DATABASE_URL` | `postgresql+psycopg://app:…@postgres:5432/app` | Async SQLAlchemy URL; must match `db/.env.local` |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | | Optional; empty disables export. Must be the same resource as the frontend for traces to correlate |
| `OTEL_SERVICE_NAMESPACE` | `flst` | With `OTEL_SERVICE_NAME` forms `cloud_RoleName` |
| `OTEL_SERVICE_NAME` | `backend` | |
| `OTEL_SERVICE_INSTANCE_ID` | | `cloud_RoleInstance`; empty uses the container hostname, so each copy is told apart |

## Telemetry

`telemetry.setup(app)` is called once in `create_app()`. Without a connection
string it only installs the log prefix. With one, it installs the
`[Backend]` log prefix, configures the Azure Monitor exporter with the service
identity above, stamps `deployment.environment` on every span and log, and
instruments FastAPI so each request becomes a `requests` row that adopts the
incoming `traceparent`. `/api/health` is excluded so the compose healthcheck
does not flood `requests`. Outbound `httpx`/`requests` calls are traced
automatically.
<!-- >>> layer:db -->
So is every database query, with its SQL but never its values.
<!-- <<< layer:db -->
`tests/test_telemetry.py` checks what is really sent. Add `tracer.start_as_current_span(...)` around expensive stages;
see [ADR-001](../decision/001-distributed-tracing-app-insights.md).

Log lines record sizes and timings, never user content.
