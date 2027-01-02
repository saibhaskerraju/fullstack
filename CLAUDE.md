# Project rules

This repository is built from a shared app template (see `factory.json`).
The standards below are decided: follow them instead of choosing your own. If
a task seems to need something they do not allow, stop and ask instead of
improvising.

## Layers
<!-- >>> layer:template -->
This template has three layers. `task init NAME=<name> ABBR=<abbr>
"LAYERS=db,api,web"` keeps only the layers an app needs and records them in
`factory.json`. `ABBR`, 4 to 6 letters, starts every name in Azure and is the
`OTEL_SERVICE_NAMESPACE`.
<!-- <<< layer:template -->

<!-- >>> layer:db -->
- `db` in `db/`: Postgres 18 and Flyway Community migrations (`db/CLAUDE.md`)
<!-- <<< layer:db -->
<!-- >>> layer:api -->
- `api` in `backend/`: FastAPI, Python 3.12, uv, async SQLAlchemy 2 (`backend/CLAUDE.md`)
<!-- <<< layer:api -->
<!-- >>> layer:web -->
- `web` in `frontend/`: Next.js 16, Node 22, client-side rendering (`frontend/CLAUDE.md`)
<!-- <<< layer:web -->

`factory.json` lists the layers this app has. Do not add a layer unless the
approved spec asks for it.

## Always keep
- `azure-mcp/`, the telemetry code (`backend/app/telemetry.py`,
  `frontend/components/app-insights-provider.tsx`, `frontend/lib/log.ts`) and
  ADR-001. Telemetry is optional at runtime: it stays off until someone sets
  `APPLICATIONINSIGHTS_CONNECTION_STRING`. Never delete or disable this code.
- Every decision record in `decision/`. A new decision that is hard to reverse
  gets its own `decision/NNN-<slug>.md` in the same format.

## Definition of done
`task verify` passes. It runs:
- `task check`: pre-commit gates (lint, format, types, security, secrets, Dockerfiles)
- `task test`: every layer's tests, against a Flyway-migrated test database, with
  at least 80% of backend and frontend code covered
<!-- >>> layer:api -->
- `task contract`: `contract/openapi.json` and the generated frontend types are current
- `task bruno`: the Bruno collection against the API as it ships, on its own stack
<!-- <<< layer:api -->
<!-- >>> layer:web -->
- `task e2e`: Playwright against the running stack
<!-- <<< layer:web -->

<!-- >>> layer:api -->
`task perf` is **not** part of it. k6 measures latency percentiles, which depend
on the machine, so it runs on demand and on a schedule instead
(`decision/009-performance-tier.md`). Never add it to `task verify`.

<!-- <<< layer:api -->
<!-- >>> layer:code -->
CodeQL scans the code too (`task codeql`, public repos only). The factory's gate
runs it, so an agent does not. Its rules are in `codeql/README.md`: read them before
writing code, and fix what it reports. Never change anything in `codeql/` to pass.

<!-- <<< layer:code -->
Layering, function size, coverage and logging are checked by code
(`decision/006-standards-checked-by-code.md`). Never change a limit to pass.

Every acceptance criterion in a spec has at least one test that names it.
Never skip, delete or weaken a test, and never add `# noqa`, `# type: ignore`,
`eslint-disable` or `@ts-ignore` to get green: fix the cause.

## Configuration and secrets
- Each layer has a tracked `.env` template and a gitignored `.env.local`.
  Never read, print or commit `.env.local` files.
- Settings are read from the environment and fail fast when a required one is
  missing. New settings go into the layer's `.env` template with a comment.

## Dependencies
- Add packages only with the layer's package manager (`uv add`, `npm install`)
  and commit the lockfile. Prefer versions published at least a week ago.
- Prefer what the template already ships before adding a library.

## Deployment
`infra/` (Bicep) and `.github/workflows/cd.yml` deploy a development environment to
Azure Container Apps (`decision/010-azure-container-apps.md`). Run `task infra:lint`
after changing a Bicep file. A new required setting goes into `infra/` too, or the
deployed app fails at startup.
Never run `task azure:setup` or `task azure:teardown`: they sign in as a person, and
create resources that cost money or delete them with their data. Ask the user to run
the setup, also after changing `infra/main.bicep`, `infra/foundation.bicep` or a module.

## Not in scope (yet)
- Authentication and authorisation: none in the template. Do not add any
  unless the spec requires it and a decision record describes it.

## Commands
Run `task --list`. All commands run in Docker; the host needs Docker, Task and
pre-commit only.

`/verify` runs every gate in order and reports what each one printed.

## Claude Code configuration
`.claude/settings.json` is committed and holds what the harness enforces rather
than what an agent is asked to remember: the commit and PR attribution, an
allowlist for this repo's own commands except those two, a refusal to
read or edit any `.env.local`, and a `PostToolUse` hook that runs `.claude/hooks/format.py` on
each file written. That hook formats those files with the same tools pre-commit
uses, so `task check` does not fail on formatting. Its image versions are pinned
in both places; bump them together.

The hook matches `Bash` as well as `Write|Edit`, because a heredoc that rewrites
a file is as common here as an edit. That needs `bashEditDiffEnabled`, which is
set here but which a project file can only turn on in auto and bypassPermissions
modes; in default mode put it in `~/.claude/settings.json` too, or Bash-made
edits go unformatted until pre-commit catches them. Personal overrides go in
`.claude/settings.local.json`, which is gitignored.

## Pull requests
Follow `.github/pull_request_template.md`. Then add a `## Tests` section: each part of
`task verify` you ran and its real result, and "not run" for the rest. Never ask the
user to fill it in. The factory writes its own pull requests this way.

## Commits
Conventional commits: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`.
