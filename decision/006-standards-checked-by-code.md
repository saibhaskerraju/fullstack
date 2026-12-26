# ADR-006: Standards checked by code

Date: 2026-12-26
Status: Accepted

## Context

Layering, small functions, test coverage and logging were rules in the
`CLAUDE.md` files. Nothing failed when code broke them, so they depended on
whoever wrote or reviewed the change.

## Decision

`task verify` fails when code breaks these rules:

<!-- >>> layer:db -->
- **Migrations** (`task db:immutable`): an applied migration never changes.
<!-- <<< layer:db -->
<!-- >>> layer:api -->
- **Layering** (`backend/tests/test_architecture.py`): routers, services,
  repositories, schemas and models import only what their layer may, and only
  `app/errors.py` uses `HTTPException`.
- **Backend function size** (ruff): at most 10 branches (`C90`) and 30
  statements (`PLR0915`) per function. `print` is banned (`T20`).
- **Backend coverage** (pytest-cov): at least 80% of lines and branches.
<!-- <<< layer:api -->
<!-- >>> layer:web -->
- **Frontend function size** (ESLint): at most 10 branches and 80 lines per
  function, not counting blank lines, comments, tests and `components/ui`.
- **Frontend logging and data access** (ESLint): no `console.*` outside
  `lib/log.ts`, and no `axios` import outside `lib/api/`.
- **Frontend coverage** (Vitest, v8): at least 80% of lines, branches,
  functions and statements. End-to-end tests do not count towards it.
<!-- <<< layer:web -->

Coverage leaves out telemetry, generated code and code from other tools.

## Consequences

- Code that breaks a rule is changed; the rule is not. Raising or lowering a
  limit needs a new decision record.
- 80% catches untested code but does not prove that tests are good. Every
  acceptance criterion still needs a test that names it.
- Coverage is measured by `task test` only, so running one test file while
  working does not fail for low coverage.
