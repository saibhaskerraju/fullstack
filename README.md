# Fullstack project

A full-stack application with a FastAPI backend and a Next.js frontend, using Docker Compose for local development.

## Prerequisites

- Docker Desktop (or Docker Engine with the Compose v2 plugin)
- [Task](https://taskfile.dev) — the cross-platform command runner used at the repo root
  - Windows: `winget install Task.Task`
  - macOS: `brew install go-task`
  - Linux: `sh -c "$(curl -sL https://taskfile.dev/install.sh)" -- -d -b /usr/local/bin`

Nothing else: Node, Python, uv, `make` and all linters run inside Docker (dev containers or pre-commit hook images). `pre-commit` is only needed if you commit from this machine — see [Pre-commit](#pre-commit).

Run `task doctor` to confirm the prerequisites are in place.

## Project docs

- [`backend/README.md`](backend/README.md) — FastAPI service: `make` targets (`run`, `lint`, `format`, `typecheck`, `security`, `check`), dependencies with uv, environment variables, `/api` route prefix.
- [`frontend/README.md`](frontend/README.md) — Next.js app: `make`/npm targets (`run`, `build`, `lint`, `format`, `typecheck`, `check`), TypeScript-only rule, the `/api` proxy to the backend, environment variables.

## Commands

All root-level commands are defined in [`Taskfile.yml`](Taskfile.yml). Run `task --list` to see them. Every task first checks that Docker is installed and the daemon is running, and fails with an actionable message if not.

| Command                  | Runs                                        | Why                                                                                               |
| ------------------------ | ------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `task up`                | `docker compose up --build`                 | Build the production images and start the stack (`compose.yml`, project `fullstack-app`).        |
| `task down`              | `docker compose down`                       | Stop and remove the stack.                                                                        |
| `task logs`              | `docker compose logs -f`                    | Tail all logs; one service with `task logs -- fastapi` or `task logs -- frontend`.                |
| `task ps`                | `docker compose ps`                         | Show stack containers and health.                                                                 |
| `task build-dev`         | `docker compose -f compose-container.yml build` | Rebuild the `*-dev` images used by the VS Code dev containers and the pre-commit hooks. Run after changing `package.json`/`package-lock.json`, `pyproject.toml`/`uv.lock`, or a Dockerfile `dev` stage. |
| `task precommit:install` | `pre-commit install` + `task build-dev`     | One-time per clone: enable the git hook and build the images the hooks run in.                   |
| `task precommit:run`     | `pre-commit run --all-files`                | Run every hook against the whole repo.                                                            |
| `task doctor`            | prerequisite checks only                    | Verify Docker, Compose, the daemon and pre-commit are available.                                  |

The underlying `docker compose` commands work too; the tasks exist so the same command is used on Windows, macOS and Linux and nobody has to remember the `-f compose-container.yml` variant.

## Start the application

```bash
task up
```

- Backend: http://localhost:8000/docs
- Frontend: http://localhost:3000 (calls the backend through the Next.js proxy at `/api/*`)

Stop with `task down`.

## Dev containers

Dev containers are in place for both the backend and the frontend (`.devcontainer/backend`, `.devcontainer/frontend`).

## Pre-commit

Hooks are defined in `.pre-commit-config.yaml` and execute inside Docker images, so Docker Desktop must be running when you commit. `pre-commit` itself is a Python tool; install it on the host with `uv tool install pre-commit` (uv downloads a managed Python if none is present) or `pipx install pre-commit`. Then:

```bash
task precommit:install   # enable the git hook and build the hook images (once)
task precommit:run       # optional first full run
```

To bypass for a single commit: `git commit --no-verify`, or skip one hook with `SKIP=<hook-id> git commit`.
