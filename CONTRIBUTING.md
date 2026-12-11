# Contributing

## Setup

1. Install Docker Desktop and [Task](https://taskfile.dev); run `task doctor`.
2. Copy `backend/.env` → `backend/.env.local` and `frontend/.env` → `frontend/.env.local`, fill in values (the `APPLICATIONINSIGHTS_CONNECTION_STRING` must point at the same App Insights resource in both).
3. `task precommit:install` — enables the git hook and builds the images the hooks run in.
4. Open the repo in VS Code and reopen in the `fullstack-backend` or `fullstack-frontend` dev container.

## Workflow

- Branch from `main`; keep pull requests focused on one change.
- Run `make check` in the service you touched before pushing. It is the same
  set of gates the pre-commit hooks enforce.
- If you changed `pyproject.toml`/`uv.lock`, `package.json`/`package-lock.json`
  or a Dockerfile `dev` stage, run `task build-dev`.
- New dependencies: pin to a version that has been published for at least a
  week; avoid `latest` and unbounded ranges.
- Architectural choices go in `decision/NNN-<slug>.md`, following the format of
  the existing records (Context, Decision, Consequences). Update an existing
  ADR rather than contradicting it silently.

## Code conventions

- Backend: ruff (`E F I B UP`), ruff format, ty, bandit, pip-audit — configured in
  `backend/pyproject.toml`. Log through `logging`; the `[Backend]` prefix is
  applied automatically.
- Frontend: TypeScript only (JavaScript source files fail lint), inline `type`
  imports, Prettier formatting. Log through `lib/log.ts`, never `console.*`
  directly, so lines reach Application Insights with the `[Frontend]` prefix.
- Standards: follow `CLAUDE.md` (root and per layer) and the decision records;
  `task verify` must pass before a change is done.
- Telemetry: log sizes, counts, durations and status — never user content. Recording content requires its own ADR.
- Secrets live only in `.env.local` files (gitignored). The `gitleaks` hook
  rejects commits that contain them.

## Commits

Hooks run on every commit and need Docker running. `git commit --no-verify`
bypasses them for one commit; `SKIP=<hook-id>` skips one hook. Use either only
when you know why the hook is wrong, and say so in the commit message.
