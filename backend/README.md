# fastapi backend

FastAPI backend. Python 3.12 and uv 0.12.24 are managed inside Docker — nothing needs to be installed on the host.

## Dependencies

Dependencies live in `backend/.venv` inside the project (already on `PATH`; the VS Code interpreter is `.venv/bin/python`). It is created by `uv sync --locked` when the dev container is created (postCreateCommand). To add or remove libraries, open a terminal inside the dev container and run:

```sh
uv add <lib>
uv add --dev <lib>
uv remove <lib>
```

This updates `pyproject.toml`/`uv.lock` in the mounted workspace; rebuild the image afterwards (or just run `uv sync --locked` to refresh the venv).

## Dev container

The dev container uses the `dev` stage of `backend/Dockerfile` via `compose-container.yml` (open the repo in VS Code → "Dev Containers: Reopen in Container" → fullstack-backend).

## Commands

Run inside the dev container from `/workspace/backend`. `make` (or `make help`) lists the targets; each one is a thin wrapper around the tool invocation shown, so you can also run that directly.

| make        | Runs                                                   | What it does                                        | Why                                                                                                                      |
| ----------- | ------------------------------------------------------ | --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `run`       | `uvicorn main:app --reload --host $HOST --port $PORT` | Dev server with hot reload                          | `python uvicorn_config.py` (the production entrypoint) only reloads when `ENV_MODE=local`; this always reloads.           |
| `lint`      | `ruff check --no-fix .`                                | Lint rules `E, F, I, B, UP` (see `pyproject.toml`)  | Read-only. `--no-fix` is explicit because `[tool.ruff] fix = true` would otherwise rewrite files on a plain `ruff check`. |
| `format`    | `ruff check --fix .` then `ruff format .`              | Autofix lint issues, then format                    | Rewrites files; run before committing.                                                                                   |
| `typecheck` | `mypy .`                                               | Static type-check                                   | Catches type errors the interpreter would only surface at runtime.                                                       |
| `security`  | `bandit -q -c pyproject.toml -r .`                     | Static security scan                                | `-c pyproject.toml` is required for bandit to honour `[tool.bandit]` (otherwise it scans `.venv`).                         |
| `check`     | `lint` → `typecheck` → `security` → `ruff format --check .` | All read-only gates                             | One command before committing; stops at the first failure and never modifies files.                                      |

`make run` sources `.env.local` in the shell first (values there may be quoted). `HOST`/`PORT` default to `0.0.0.0`/`8000` if unset; pass another file with `make run ENV_FILE=.env.other`.

## API routes

All routes except the root `/` (used by the compose healthcheck) are mounted under the `/api` prefix via `APIRouter(prefix="/api")` in `main.py`. The frontend proxy forwards `/api/*` unchanged, so a browser request to `/api/health` reaches `GET /api/health` here.

## Environment variables

Required: `ENV_MODE`, `PORT`, `HOST`, `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL_NAME` — read from `backend/.env.local` by compose.
