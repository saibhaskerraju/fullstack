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
- **API behaviour** (`task bruno`): every request in the collection asserts, and
  the task fails on the first that does not hold (ADR-008).
<!-- <<< layer:api -->
<!-- >>> layer:web -->
- **Frontend function size** (ESLint): at most 10 branches and 80 lines per
  function, not counting blank lines, comments, tests and `components/ui`.
- **Frontend logging and data access** (ESLint): no `console.*` outside
  `lib/log.ts`, and no `axios` import outside `lib/api/`.
- **Frontend coverage** (Vitest, v8): at least 80% of lines, branches,
  functions and statements. End-to-end tests do not count towards it.
<!-- >>> layer:api -->
- **Operation coverage** (`task e2e`): every operation in
  `contract/openapi.json` is exercised by at least one Playwright test, health
  probes excepted. This is the end-to-end tier's measure in place of a coverage
  percentage (ADR-008).
<!-- <<< layer:api -->
<!-- <<< layer:web -->

Coverage leaves out telemetry, generated code and code from other tools. The
80% limits above are the unit tier's alone: Bruno and Playwright run out of
process against the production image and count towards neither (ADR-008).

## Consequences

- Code that breaks a rule is changed; the rule is not. Raising or lowering a
  limit needs a new decision record.
- 80% catches untested code but does not prove that tests are good. Every
  acceptance criterion still needs a test that names it.
- Coverage is measured by `task test` only, so running one test file while
  working does not fail for low coverage.
