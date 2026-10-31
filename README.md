# fullstack

A production-shaped template for a **full-stack application**: FastAPI backend,
Next.js 16 frontend, and end-to-end distributed tracing into Azure
Application Insights. Everything — runtime, dev containers, linters, formatters,
security scanners — runs in Docker. The host needs Docker and
[Task](https://taskfile.dev), nothing else.

## Features

**Runtime**

- Two-service Compose stack (`compose.yml`): FastAPI + Next.js, each with a healthcheck and ordered startup
- Multi-stage Dockerfiles: pinned base images, non-root runtime user, Next.js standalone output
- Next.js proxies `/api/*` to the backend, so the browser only ever talks same-origin and W3C trace headers survive the hop
- Runtime configuration: secrets come from `.env.local` at container start, never baked into images

**Observability**

- Azure Monitor OpenTelemetry on the backend, Application Insights JS SDK in the browser
- One `operation_Id` from page view → browser fetch → FastAPI request → log lines, across both services ([ADR-001](decision/001-distributed-tracing-app-insights.md))
- Service identity (`cloud_RoleName`, `cloud_RoleInstance`, `deployment.environment`) driven by `OTEL_*` env vars
- `[Frontend]` / `[Backend]` log lines exported to the `traces` table; logs carry sizes and timings, never user content

**Developer experience**

- VS Code dev containers for backend and frontend with curated extensions and format-on-save
- `Taskfile.yml` at the root for the cross-platform commands; `make` inside each service
- Bruno API collection (`bruno/`)
- Architecture decision records in `decision/`
- Azure MCP server (`compose.azure-mcp.yml`) so any MCP-capable editor can query your Azure resources and App Insights telemetry read-only

**Code quality and security gates**

| Scope | Tool | Checks |
|---|---|---|
| Backend | ruff | lint (`E F I B UP`) and format |
| Backend | mypy | static types |
| Backend | bandit | Python security anti-patterns |
| Frontend | ESLint 9 (flat config) | `next/core-web-vitals`, `next/typescript`, inline type imports, TypeScript-only source rule |
| Frontend | Prettier | formatting |
| Frontend | `tsc --noEmit` | types |
| Frontend | semgrep `p/typescript` | security patterns |
| Frontend | npm audit | high-severity dependency CVEs |
| Dockerfiles | hadolint | Dockerfile best practices |
| Repo | gitleaks | committed secrets |
| Repo | pre-commit-hooks | whitespace, EOF, YAML/JSON/TOML validity, merge markers, large files |

All of these run as pre-commit hooks inside Docker images, and the backend/frontend
ones are also exposed as `make check` in each service.

## Prerequisites

- [Git](https://git-scm.com)
- Docker Desktop (or Docker Engine with the Compose v2 plugin)
- [Task](https://taskfile.dev)
  - Windows: `winget install Task.Task`
  - macOS: `brew install go-task`
  - Linux: `sh -c "$(curl -sL https://taskfile.dev/install.sh)" -- -d -b /usr/local/bin`
- `pre-commit` only if you commit from this machine: `uv tool install pre-commit` or `pipx install pre-commit`
  (requires [uv](https://docs.astral.sh/uv/) or [pipx](https://pipx.pypa.io) on the host)
- VS Code with the [Dev Containers](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers) extension, only if you want to use the dev containers

Run `task doctor` to confirm.

## Quick start

1. Create the local env files from the tracked templates:

   ```bash
   cp backend/.env backend/.env.local
   cp frontend/.env frontend/.env.local
   ```

   Fill in `APPLICATIONINSIGHTS_CONNECTION_STRING` in both (same App Insights
   resource, otherwise traces will not correlate). `.env.local` is gitignored.

2. Build and start:

   ```bash
   task up
   ```

3. Open:

   - Frontend: http://localhost:3000
   - Backend OpenAPI: http://localhost:8000/docs

Stop with `task down`.

## Repository layout

```
.
├── backend/                 FastAPI service (Python 3.12, uv)
│   ├── main.py              routes under /api
│   ├── telemetry.py         Azure Monitor / OpenTelemetry setup
│   ├── settings.py          env-driven settings, fail fast when missing
│   ├── Dockerfile           stages: base → build → dev / runtime
│   ├── makefile             run · lint · format · typecheck · security · check
│   └── .env                 tracked template → copy to .env.local
├── frontend/                Next.js 16 app (Node 22)
│   ├── app/                 routes, /config endpoint
│   ├── components/          app-insights-provider
│   ├── lib/                 api client, logger
│   ├── proxy.ts             /api/* → BACKEND_BASEURL
│   ├── eslint.config.mjs    flat config
│   ├── makefile             run · build · lint · format · typecheck · check
│   └── .env                 tracked template → copy to .env.local
├── .devcontainer/           backend/ and frontend/ dev containers
├── azure-mcp/               Azure MCP server docs, env template, smoke-test script
├── bruno/                   API collection
├── decision/                architecture decision records
├── compose.yml              production-shaped stack (project fullstack-app)
├── compose-container.yml    dev-container / hook images (project fullstack)
├── compose.azure-mcp.yml    Azure MCP server
├── Taskfile.yml             root commands
└── .pre-commit-config.yaml  all gates, Docker-based
```

## Commands

Root commands live in `Taskfile.yml`; run `task --list`. Each one checks that
Docker is installed and running before doing anything.

| Command | Runs | Purpose |
|---|---|---|
| `task up` | `docker compose up --build` | Build production images and start the stack |
| `task down` | `docker compose down` | Stop and remove the stack |
| `task logs [-- svc]` | `docker compose logs -f` | Tail logs, optionally for `fastapi` or `frontend` |
| `task ps` | `docker compose ps` | Containers and health |
| `task build-dev` | `docker compose -f compose-container.yml build` | Rebuild the `*-dev` images used by dev containers and pre-commit hooks. Needed after changing `pyproject.toml`/`uv.lock`, `package.json`/`package-lock.json` or a Dockerfile `dev` stage |
| `task mcp:up` | `docker compose -f compose.azure-mcp.yml up -d` | Start the Azure MCP server on `127.0.0.1:8080`; requires `azure-mcp/.env.local` |
| `task mcp:down` | `docker compose -f compose.azure-mcp.yml down` | Stop it |
| `task mcp:logs` | `docker compose -f compose.azure-mcp.yml logs -f` | Tail its logs |
| `task precommit:install` | `pre-commit install` + `task build-dev` | One-time per clone |
| `task precommit:run` | `pre-commit run --all-files` | Every gate against the whole repo |
| `task doctor` | — | Verify host prerequisites |

Inside a dev container, each service has a `makefile`; `make` lists the targets
and `make check` runs every read-only gate. See [`backend/README.md`](backend/README.md)
and [`frontend/README.md`](frontend/README.md).

## Development

### Dev containers

Open the repo in VS Code and choose **Dev Containers: Reopen in Container**,
then pick `fullstack-backend` or `fullstack-frontend`. Both use the `dev` stage
of the service Dockerfile via `compose-container.yml`, mount the repo at
`/workspace`, and come with the language extensions, linters and
format-on-save configured. The same images back the pre-commit hooks, so what
the editor shows is what the hook enforces.

### Adding dependencies

- Backend: `uv add <pkg>` / `uv add --dev <pkg>` inside the dev container, then `task build-dev`.
- Frontend: `npm install <pkg>` inside the dev container, then `task build-dev`.

Prefer versions that have been published for at least a week. The
`build-tool-images` hook rebuilds the images automatically when a lockfile
changes in a commit.

### Pre-commit

Hooks are defined in `.pre-commit-config.yaml` and run inside Docker, so Docker
Desktop must be running when you commit.

```bash
task precommit:install   # once per clone
task precommit:run       # whole repo
```

Bypass one commit with `git commit --no-verify`, or one hook with
`SKIP=<hook-id> git commit`.

## Observability

Both services export to one Application Insights resource. The browser SDK
adds a `traceparent` header to every `/api/*` call; the Next.js proxy forwards
it; FastAPI adopts it. The result for a single `GET /api/health` from the page:

```
pageView     fullstack.frontend  Fullstack
trace        fullstack.frontend  [Frontend] sending health request
dependency   fullstack.frontend  GET /api/health                  106 ms
trace        fullstack.frontend  [Frontend] health response received in 111 ms
```

All rows share one `operation_Id`. Note there is no backend `request` row for
`/api/health`: that route is deliberately excluded from server spans so the
30 s compose healthcheck does not flood `requests`. Any other route — e.g.
`GET /` — is traced normally and also produces `[Backend]` trace rows.

Configuration is runtime-only (`APPLICATIONINSIGHTS_CONNECTION_STRING`,
`OTEL_SERVICE_NAMESPACE`, `OTEL_SERVICE_NAME`, `OTEL_SERVICE_INSTANCE_ID`,
`ENV_MODE` in each service's `.env.local`); the frontend fetches its values
from `/config`. Meaning of each variable, KQL examples and the correlation-ID
semantics are in
[ADR-001](decision/001-distributed-tracing-app-insights.md).

Browser privacy extensions commonly block the ingestion endpoint; test from a
clean profile if frontend rows are missing.

## Azure MCP server

`compose.azure-mcp.yml` runs Microsoft's Azure MCP Server as a long-lived HTTP
endpoint on `127.0.0.1:8080` so any MCP-capable editor can list resources,
read metrics and run KQL against App Insights, read-only, authenticated as a
service principal. Setup, required RBAC roles and a smoke test are in
[`azure-mcp/README.md`](azure-mcp/README.md).

## Using this repository as a template

1. Rename `fullstack`: `name:` and `container_name`/`image` in `compose.yml`,
   image names in `compose-container.yml`, devcontainer `name`s, the
   `fullstack-*-dev` entries in `.pre-commit-config.yaml`, `OTEL_SERVICE_NAMESPACE`
   in both `.env` files, and `name` in `frontend/package.json`.
2. Grow the backend API in `backend/main.py`; add `tracer.start_as_current_span`
   around expensive stages (see ADR-001).
3. Create an Application Insights resource and set the connection string, or
   remove the telemetry setup if you do not want it.
4. Decide whether to keep `decision/001` (tracing); add your own as
   `decision/NNN-<slug>.md` in the same format.
5. Swap the `LICENSE` if the Unlicense is not what you want.

### Deliberately not included (yet)

- CI workflows — the gates exist as pre-commit hooks; wiring them into GitHub
  Actions is a `pre-commit run --all-files` job away.
- Automated tests on either side.
- Authentication or rate limiting on the backend API.

## Decision records

- [001 — Distributed tracing with Application Insights](decision/001-distributed-tracing-app-insights.md): W3C propagation, OTel identity variables, correlation ID semantics, auto vs manual spans.

## Contributing and security

See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`SECURITY.md`](SECURITY.md).

## License

[Unlicense](LICENSE) — public domain.
