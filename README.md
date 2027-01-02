# fullstack

A production-shaped template for **full-stack applications**: Postgres with
Flyway migrations, a FastAPI backend, a Next.js 16 frontend, and end-to-end
distributed tracing into Azure Application Insights. Everything (runtime, dev
containers, linters, tests, security scanners) runs in Docker. The host needs
Docker, [Task](https://taskfile.dev) and pre-commit, nothing else.

<!-- >>> layer:template -->
It is the base that apps are built from, by people or by a software factory.
An app keeps only the **layers** it needs (`db`, `api`, `web`); see
[Starting an app](#starting-an-app).
<!-- <<< layer:template -->

## Features

**Runtime**

<!-- >>> layer:db -->
- Postgres 18 in `compose.yml`; a one-shot `flyway` service applies the SQL
  migrations in `db/` once Postgres is healthy, and the backend starts after it
<!-- <<< layer:db -->
- Compose stack with healthchecks and ordered startup; ports and project name
  overridable, so several stacks can run side by side
- Multi-stage Dockerfiles: pinned base images, non-root runtime user, Next.js standalone output
<!-- >>> layer:api -->
- Next.js proxies `/api/*` to the backend, so the browser only ever talks same-origin and W3C trace headers survive the hop
<!-- <<< layer:api -->
- Runtime configuration: secrets come from `.env.local` at container start, never baked into images

**Standards** (the full list is in [`CLAUDE.md`](CLAUDE.md) and `decision/`)

<!-- >>> layer:db -->
- Flyway Community, forward-only, immutable SQL migrations; uuid keys,
  `created_at`/`updated_at` with a trigger ([ADR-002](decision/002-database-postgres-flyway-sqlalchemy.md))
<!-- <<< layer:db -->
<!-- >>> layer:api -->
- Async SQLAlchemy 2 + psycopg 3, router → service → repository layout,
  RFC 9457 problem-details errors, `/api/v1` routes, `Page[T]` pagination,
  `snake_case` JSON ([ADR-005](decision/005-api-conventions.md))
- OpenAPI contract in `contract/openapi.json`; frontend types generated from it
<!-- <<< layer:api -->
<!-- >>> layer:web -->
- Client-side rendering only, TanStack Query + axios, Tailwind CSS v4 and
  shadcn/ui, react-hook-form + zod ([ADR-003](decision/003-client-side-rendering.md))
<!-- <<< layer:web -->

**Observability**

- Azure Monitor OpenTelemetry on the backend, Application Insights JS SDK in the browser
- Telemetry is optional: without `APPLICATIONINSIGHTS_CONNECTION_STRING` nothing is exported, and the code stays in place for whoever adds it later
- One `operation_Id` from page view → browser fetch → FastAPI request → log lines, across both services ([ADR-001](decision/001-distributed-tracing-app-insights.md))
- `[Frontend]` / `[Backend]` log lines exported to the `traces` table; logs carry sizes and timings, never user content
- Azure MCP server (`compose.azure-mcp.yml`) so any MCP-capable editor can query your Azure resources and App Insights telemetry read-only

**Quality gates** ([ADR-004](decision/004-quality-tooling.md))

`task verify` is the definition of done, locally and in CI (`.github/workflows/ci.yml`).

| Scope | Tool | Checks |
|---|---|---|
<!-- >>> layer:db -->
| Database | Flyway | migrations apply to an empty Postgres; applied migrations never change |
| Database | Squawk | migrations that lock a busy table, lose data or break the running app |
| Database | SQLFluff | SQL formatting |
<!-- <<< layer:db -->
<!-- >>> layer:api -->
| Backend | ruff | lint (`E F I B UP`), function size (`C90 PLR0915`), no `print` (`T20`), format |
| Backend | ty | static types, every rule an error |
| Backend | bandit | Python security anti-patterns |
| Backend | pytest + httpx | unit and API tests, database tests against a migrated Postgres, schema drift test, layering, 80% coverage |
| API | contract check | `contract/openapi.json` and generated frontend types are current |
<!-- <<< layer:api -->
<!-- >>> layer:web -->
| Frontend | ESLint 9, Prettier, `tsc` | lint, function size, no `console`, formatting, types |
| Frontend | semgrep `p/typescript`, npm audit | security patterns, high-severity dependency CVEs |
| Frontend | Vitest + Testing Library | component and unit tests, client-side rendering rule, 80% coverage |
| Frontend | Playwright | end-to-end tests against the running stack |
<!-- <<< layer:web -->
<!-- >>> layer:code -->
| Code | CodeQL (`task codeql`, public repos only) | security across files, and the rules in `codeql/README.md` |
<!-- <<< layer:code -->
| Dockerfiles | hadolint | Dockerfile best practices |
| Repo | gitleaks, pre-commit-hooks | committed secrets, whitespace, YAML/JSON/TOML validity, merge markers, large files |

## Prerequisites

- [Git](https://git-scm.com)
- Docker Desktop (or Docker Engine with the Compose v2 plugin)
- [Task](https://taskfile.dev)
  - Windows: `winget install Task.Task`
  - macOS: `brew install go-task`
  - Linux: `sh -c "$(curl -sL https://taskfile.dev/install.sh)" -- -d -b /usr/local/bin`
- `pre-commit`: `uv tool install pre-commit` or `pipx install pre-commit`
  (Windows: `winget install astral-sh.uv`, then `uv tool install pre-commit`)
- VS Code with the [Dev Containers](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers) extension, only if you want to use the dev containers

Run `task doctor` to confirm.

Every command in this README works the same in PowerShell, cmd and bash: Task
runs its commands in its own shell, and everything else runs in Docker.

<!-- >>> layer:template -->
## Starting an app

```bash
task init NAME=<app-name> ABBR=<abbr> "LAYERS=db,api,web"
```

`ABBR` is the project's abbreviation, 4 to 6 lowercase letters. It starts every name
in Azure (`flst-dev`, `flst-backend`) and every service in App Insights
(`flst.backend`). Azure cannot rename resources, so choose it well.

Quote `LAYERS=...`: PowerShell would otherwise split it at the commas.
Then, for an app with an `api` layer, `task contract:update`; and in every
case commit the result, because `task verify` compares generated files with git.

Allowed layer sets: `db`, `api`, `db,api`, `web`, `web,api`, `db,api,web`
(`web,db` is refused: the browser reaches data only through the API).
`init` removes the folders, compose services, tasks, hooks, CI steps and docs of
unused layers, renames `fullstack` to the app name and `flst` to its
abbreviation, writes `factory.json` (name, abbreviation, layers, template commit) and removes itself. If the app has an `api`
layer, run `task contract:update` afterwards. `azure-mcp/` and the telemetry
code are always kept.
<!-- <<< layer:template -->

## Quick start

1. Create the local env files from the tracked templates, then edit them
   (database password; App Insights connection string if you want telemetry):

   ```bash
   task env:local
   ```

2. Build and start:

   ```bash
   task up
   ```

3. Open:

<!-- >>> layer:web -->
   - Frontend: http://localhost:3000
<!-- <<< layer:web -->
<!-- >>> layer:api -->
   - Backend OpenAPI: http://localhost:8000/docs
<!-- <<< layer:api -->
<!-- >>> layer:db -->
   - Postgres: `localhost:5432` (`task db:psql`)
<!-- <<< layer:db -->

Stop with `task down`.

## Repository layout

```
.
<!-- >>> layer:db -->
├── db/                      Flyway migrations (own image), seed data, checks
<!-- <<< layer:db -->
<!-- >>> layer:api -->
├── backend/                 FastAPI service (Python 3.12, uv): app/, tests/
├── contract/openapi.json    API contract exported from the backend
├── bruno/                   API collection
<!-- <<< layer:api -->
<!-- >>> layer:web -->
├── frontend/                Next.js 16 app (Node 22): app/, components/, lib/, e2e/
<!-- <<< layer:web -->
├── azure-mcp/               Azure MCP server docs, env template, smoke-test script
├── infra/                   Bicep for Azure Container Apps, setup guide
├── decision/                architecture decision records
├── compose.yml              the stack (project fullstack-app)
├── compose.test.yml         test database and test runners (project fullstack-test)
├── compose-container.yml    dev-container / hook images
├── compose.azure-mcp.yml    Azure MCP server
├── Taskfile.yml             root commands
├── CLAUDE.md                project standards (each layer folder has its own)
└── .pre-commit-config.yaml  all gates, Docker-based
```

## Commands

Run `task --list`. Every command runs in Docker.

| Command | Purpose |
|---|---|
| `task verify` | Every gate: `check`, `test`, `contract`, `bruno`, `e2e` (the definition of done) |
| `task check` | pre-commit gates on all files |
| `task test` | Each layer's tests; backend tests run against a fresh Flyway-migrated Postgres |
| `task contract` / `task contract:update` | Check / regenerate `contract/openapi.json` and the frontend types |
| `task bruno` | Run the Bruno collection against the API on a throwaway stack |
| `task e2e` | Start the stack and run Playwright against it; pictures go to `frontend/test-results/screens/` |
<!-- >>> layer:code -->
| `task codeql` / `task codeql:test` | Scan the code with CodeQL (public repos only) / test its rules ([codeql/README.md](codeql/README.md)) |
<!-- <<< layer:code -->
| `task up` / `task up:detached` / `task down` | Start (foreground / background, waits until healthy) and stop the stack |
| `task logs [-- svc]` / `task ps` | Logs and container status |
| `task db:migrate` / `task db:info` / `task db:psql` | Apply migrations, show their status, open psql |
| `task db:immutable [-- <ref>]` | Fail if a versioned migration on the base ref changed |
| `task env:local` | Create missing `.env.local` files from the templates |
| `task build-dev` | Rebuild the dev-container, hook and test images (after dependency changes) |
| `task precommit:install` / `task precommit:run` | Enable / run the git hook |
| `task mcp:up` / `task mcp:down` / `task mcp:logs` | Azure MCP server |
| `task infra:lint` | Compile and lint the Bicep files ([infra/README.md](infra/README.md)) |
| `task azure:setup` / `task azure:logout` | Create an Azure environment (`ENV=dev` by default) and connect GitHub to it / forget the sign-ins |
| `task azure:teardown` | Delete an environment again, with its data and apps, and the images in GHCR with the last one |
| `task doctor` | Verify host prerequisites |

Running several stacks at once (for example one per factory job): set
`APP_PROJECT`, `TEST_PROJECT`, `POSTGRES_PORT`, `API_PORT` and `WEB_PORT` in
the environment.

## Development

### Dev containers

Open the repo in VS Code and choose **Dev Containers: Reopen in Container**,
then pick the backend or frontend container. Both use the `dev` stage of the
service Dockerfile via `compose-container.yml`, mount the repo at
`/workspace`, and come with the language extensions, linters and
format-on-save configured. The same images back the pre-commit hooks and the
tests, so what the editor shows is what the gates enforce.

### Adding dependencies

- Backend: `uv add <pkg>` / `uv add --dev <pkg>` inside the dev container, then `task build-dev`.
- Frontend: `npm install <pkg>` inside the dev container, then `task build-dev`.

Prefer versions that have been published for at least a week.

### Pre-commit

```bash
task precommit:install   # once per clone
task precommit:run       # whole repo
```

## Observability

Both services export to one Application Insights resource. The browser SDK
adds a `traceparent` header to every `/api/*` call; the Next.js proxy forwards
it; FastAPI adopts it. The result for a single `GET /api/health` from the page:

```
pageView     flst.frontend  Fullstack
trace        flst.frontend  [Frontend] sending GET /api/health
dependency   flst.frontend  GET /api/health                  106 ms
trace        flst.frontend  [Frontend] GET /api/health response received in 111 ms
```

All rows share one `operation_Id`. Note there is no backend `request` row for
`/api/health`: that route is deliberately excluded from server spans so the
30 s compose healthcheck does not flood `requests`. Any other route — e.g.
`GET /` — is traced normally and also produces `[Backend]` trace rows.

Configuration is runtime-only (`APPLICATIONINSIGHTS_CONNECTION_STRING`,
`OTEL_SERVICE_NAMESPACE`, `OTEL_SERVICE_NAME`, `OTEL_SERVICE_INSTANCE_ID`,
`ENV_MODE`, `LOG_LEVEL` in each service's `.env.local`); the frontend fetches its values
from `/config`. Meaning of each variable, KQL examples and the correlation-ID
semantics are in
[ADR-001](decision/001-distributed-tracing-app-insights.md).

Browser privacy extensions commonly block the ingestion endpoint; test from a
clean profile if frontend rows are missing.

## Deployment

When `ci` passes on `master`, `.github/workflows/cd.yml` pushes the images to
GHCR, keeps the newest two of each, and deploys them to the `dev` environment in Azure
Container Apps. Others, such as `prod`, are deployed by hand. The
deployment is skipped until you run `task azure:setup`:
[`infra/README.md`](infra/README.md).

## Azure MCP server

`compose.azure-mcp.yml` runs Microsoft's Azure MCP Server as a long-lived HTTP
endpoint on `127.0.0.1:8080` so any MCP-capable editor can list resources,
read metrics and run KQL against App Insights, read-only, authenticated as a
service principal. Setup, required RBAC roles and a smoke test are in
[`azure-mcp/README.md`](azure-mcp/README.md).

## Not included (yet)

- Authentication, authorisation and rate limiting. A deployed app is open to
  everyone unless you limit it
  ([ADR-010](decision/010-azure-container-apps.md)): do not put private data in one
  until an auth decision is recorded.
- Production safeguards. `infra/` can deploy a `prod` environment, without high
  availability or sign-in.

## Decision records

- [001: Distributed tracing with Application Insights](decision/001-distributed-tracing-app-insights.md)
<!-- >>> layer:db -->
- [002: Postgres schema owned by Flyway, accessed with async SQLAlchemy](decision/002-database-postgres-flyway-sqlalchemy.md)
<!-- <<< layer:db -->
<!-- >>> layer:web -->
- [003: Client-side rendering in Next.js](decision/003-client-side-rendering.md)
<!-- <<< layer:web -->
- [004: Quality tooling and the definition of done](decision/004-quality-tooling.md)
<!-- >>> layer:api -->
- [005: HTTP API conventions](decision/005-api-conventions.md)
<!-- <<< layer:api -->
- [006: Standards checked by code](decision/006-standards-checked-by-code.md)
<!-- >>> layer:code -->
- [007: CodeQL for rules that need to understand the code](decision/007-codeql.md)
<!-- <<< layer:code -->
- [010: Deployment to Azure Container Apps](decision/010-azure-container-apps.md)

## Contributing and security

See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`SECURITY.md`](SECURITY.md).

## License

[Unlicense](LICENSE) — public domain.
