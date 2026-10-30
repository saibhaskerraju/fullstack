# backend

FastAPI service. Python 3.12 and uv are managed inside Docker; nothing is
installed on the host.

## Layout

| File | Purpose |
|---|---|
| `main.py` | App, `/api` router |
| `settings.py` | Reads env vars; raises at import if a required one is missing |
| `telemetry.py` | Azure Monitor OpenTelemetry setup, FastAPI instrumentation, `[Backend]` log prefix |
| `uvicorn_config.py` | Production entrypoint (reload only when `ENV_MODE=local`) |
| `pyproject.toml` | Dependencies and ruff / mypy / bandit configuration |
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
| `run` | `uvicorn main:app --reload` | Sources `.env.local` first; `HOST`/`PORT` default to `0.0.0.0`/`8000`. Another file: `make run ENV_FILE=.env.other` |
| `lint` | `ruff check --no-fix .` | Rules `E F I B UP`. `--no-fix` because `fix = true` in `pyproject.toml` would otherwise rewrite on a plain check |
| `format` | `ruff check --fix .` then `ruff format .` | Rewrites files |
| `typecheck` | `mypy .` | |
| `security` | `bandit -q -c pyproject.toml -r .` | `-c` is required for bandit to honour `[tool.bandit]` and skip `.venv` |
| `check` | lint → typecheck → security → `ruff format --check .` | All read-only gates; stops at first failure |

The same tools run as pre-commit hooks from the repo root.

## API

All routes except `/` are under the `/api` prefix (`APIRouter(prefix="/api")`).
The frontend proxy forwards `/api/*` unchanged.

| Route | Purpose |
|---|---|
| `GET /` | Hello message |
| `GET /api/health` | Compose healthcheck; excluded from tracing |

OpenAPI UI: http://localhost:8000/docs

## Environment variables

All are required except `OTEL_SERVICE_INSTANCE_ID`; `settings.py` fails at
import if a required one is missing or empty.

| Variable | Example | Purpose |
|---|---|---|
| `ENV_MODE` | `prd` / `local` | `local` enables uvicorn reload and proxy headers; exported to App Insights as `deployment.environment` |
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8000` | Bind port |
| `OPENAI_BASE_URL` | `https://openrouter.ai/api/v1` | OpenAI-compatible endpoint base URL |
| `OPENAI_API_KEY` | | API key for the OpenAI-compatible endpoint |
| `OPENAI_MODEL_NAME` | `openai/gpt-4.1-nano` | Model to call |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | | Must be the same resource as the frontend for traces to correlate |
| `OTEL_SERVICE_NAMESPACE` | `fullstack` | With `OTEL_SERVICE_NAME` forms `cloud_RoleName` |
| `OTEL_SERVICE_NAME` | `backend` | |
| `OTEL_SERVICE_INSTANCE_ID` | `local` | `cloud_RoleInstance`; empty falls back to the container hostname |

## Telemetry

`telemetry.setup(app)` is called once at import in `main.py`. It installs the
`[Backend]` log prefix, configures the Azure Monitor exporter with the service
identity above, stamps `deployment.environment` on every span and log, and
instruments FastAPI so each request becomes a `requests` row that adopts the
incoming `traceparent`. `/api/health` is excluded so the compose healthcheck
does not flood `requests`. Outbound `httpx`/`requests` calls are traced
automatically. Add `tracer.start_as_current_span(...)` around expensive stages;
see [ADR-001](../decision/001-distributed-tracing-app-insights.md).

Log lines record sizes and timings, never user content.
