# ADR-004: Quality tooling and the definition of done

Date: 2026-12-05
Status: Accepted

## Context

Work in apps built from this template is done largely by agents. "Done" must
be a command that passes or fails, identical on a laptop and in CI.

## Decision

- `task verify` is the definition of done: `task check` (pre-commit gates),
  `task test` (pytest against a Flyway-migrated test database, Vitest),
  `task contract` (OpenAPI and generated types up to date) and `task e2e`
  (Playwright against the running stack).
- Backend: **ruff** (lint and format), **ty** (types, every rule an error),
  **bandit**, **pytest** with **httpx**. ty replaced mypy; it reached 1.0 in
  December 2026.
<!-- >>> layer:db -->
- Database: **Squawk** refuses unsafe migrations and **SQLFluff** formats SQL,
  both in `task check`. Squawk can format too, but its style would rewrite
  migrations that must never change. pgFormatter has no maintained package to
  run in a hook. CodeQL does not read SQL files. A new version of either tool
  must accept the merged migrations as they are.
<!-- <<< layer:db -->
- Frontend: ESLint, Prettier, `tsc`, semgrep, npm audit, **Vitest** with
  Testing Library, **Playwright**.
- The API contract is the OpenAPI document exported to
  `contract/openapi.json`; frontend types in `lib/api/schema.d.ts` are
  generated from it with openapi-typescript, never written by hand.
- CI (`.github/workflows/ci.yml`) runs the same tasks. No agent runs in CI.

## Consequences

- Everything runs in Docker images pinned in this repo, so results do not
  depend on the host.
- A change that alters the API must commit the regenerated contract and
  types, which makes API changes visible in review.
