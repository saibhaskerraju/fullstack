# Plan: test tiers — unit < Bruno < e2e

Branch: `claude/test-tiers`
Date: 2026-12-31
Status: approved by the repo owner, in progress

## Goal

Make the three test tiers explicit, ordered and enforced by code:

| Tier | Runs | Owns | Does not try to prove |
|---|---|---|---|
| Unit (pytest non-db, Vitest) | `task test` | Pure logic and states unreachable from outside: loading and error states, `describeError`, `PageParams` bounds, settings fail-fast, error-to-status mapping | Anything a real request can demonstrate |
| **Integration (Bruno)** | `task bruno` | Every endpoint x every documented status code, over a real socket into the production container: status codes, `Location`, `application/problem+json`, pagination envelope, DB constraints surfacing as 409 | UI behaviour |
| **End-to-end (Playwright)** | `task e2e` | Every UI action that reaches the database, and the full create-read-update-delete journey | Edge-case matrices |

The ordering rule, which belongs in both layer `CLAUDE.md` files:

> Lower tiers are not deleted, but where a higher tier proves a behaviour, the
> higher tier is authoritative and the lower one may stay shallow.

Nothing is removed. No coverage threshold moves. ADR-006's 80% limits stand.

## Decisions already taken

1. **`page.route()` is banned for the app's own `/api/*` routes**, permitted for
   genuine third parties. Playwright's own best-practices page says to mock
   third-party dependencies only — "only test what you control". Error-state
   coverage therefore stays in Vitest, which already covers all three states of
   `HealthStatus` deterministically.
2. **The example resource lives in the template and is stripped by `task init`.**
   A git branch cannot serve as a reference: an app repo is a transformed copy of
   the working tree and has no remote pointing at the template, so an agent in an
   app can never read another branch. Reference therefore comes from fenced
   snippets in `CLAUDE.md`, which survive `init`; validation comes from real code,
   which does not.
3. **Bruno is a factory deliverable, not hand-maintained** — created per
   acceptance criterion by the test-writer agent, like the Playwright tests.
4. **`/api/health*` is exempt from operation coverage.** The probes are called by
   the compose healthcheck, not by a user. Without the exemption the gate would
   demand a UI for `/api/health/db`, which nothing in the frontend calls.
5. **e2e test data is namespaced per worker** using `testInfo.parallelIndex`,
   rather than dropping to `workers: 1`. Playwright isolates the browser, never
   the database, and `compose.yml` keeps a persistent `postgres-data` volume.
6. **`task bruno` gets its own throwaway stack**, torn down with `--volumes`, so
   rows it creates cannot break e2e's empty-state assertions.
7. **Bruno runs from the official `usebruno/cli` image**, not npm. Entrypoint is
   already `bru`; the collection mounts at `/bruno`. No Dockerfile, no
   `package.json`, no lockfile, and no change to the hadolint hook's file regex.

## Already true, and therefore not in scope

The factory already enforces acceptance-criterion traceability mechanically.
`factory/checks.py:_check_tests` fails a job when any criterion has no test
naming it, using only the lines that job added to files matching
`paths.is_test()`. A separate traceability check in `task verify` would duplicate
it. Playwright is already produced per acceptance criterion by the same chain:
`agents/planner.md` writes the row, the test-writer writes the test,
`agents/ui-reviewer.md` verifies one exists per criterion.

## Verify order

`task verify` becomes:

```
check -> test -> contract -> bruno -> e2e
```

`contract` stays ahead of `bruno` because Bruno's asserts are written against the
committed OpenAPI document: a stale contract should fail before the asserts that
depend on it run.

---

## Phase 1 — decisions and instructions

1. New `decision/008-test-tiers.md`: the tier table, the ordering rule, what each
   tier owns, and the decisions listed above. Declares e2e the primary gate and
   Bruno the integration gate.
2. Amend `decision/004-quality-tooling.md` lines 13-16: `task verify` gains
   `task bruno` between `contract` and `e2e`; add Bruno to the tooling list.
3. Amend `decision/006-standards-checked-by-code.md` **additively**: Bruno and the
   e2e operation-coverage gate join the list of standards checked by code, and
   restate that neither counts toward the 80% thresholds. Nothing in 006 is
   superseded.
4. Rewrite the Tests sections of `backend/CLAUDE.md` and `frontend/CLAUDE.md`:
   the tier table, the ordering rule, the Playwright house style (user-facing
   locators, awaited web-first assertions, never `waitForTimeout`, one
   `test.step` per user action), the per-worker data-namespacing rule, and the
   `page.route()` ban.

## Phase 2 — the Bruno runner

5. `compose.yml`: a `bruno` service under `profiles: ["bruno"]`, mirroring the
   existing `e2e` service — `image: usebruno/cli:4.1`,
   `volumes: - ./bruno/fullstack:/bruno`,
   `depends_on: fastapi: condition: service_healthy`,
   `command: ["run", "-r", "--env", "ci", "--bail"]`.
6. `bruno/fullstack/environments/ci.yml` with `backend_baseurl: http://fastapi:8000`,
   alongside the existing `local.yml`.
7. Asserts on the collection's root requests, which have none today:
   `health.yml`, a new `health-db.yml`, and negative requests for 404 on an
   unknown path, 405 on a wrong method, the `application/problem+json` content
   type and the `Problem` body shape. These need no domain resource and are what
   a fresh app's first `task bruno` runs. Root requests keep `seq` 1-9; example
   folders start at 10.
8. Gitignore the reporter outputs.

## Phase 3 — wire it into verify

9. `task bruno` in `Taskfile.yml`, inside a `>>> layer:api` block: bring up
   `postgres`, `flyway` and `fastapi` only (no frontend) with `--wait`, run the
   collection, tear down with `--volumes` via `defer`.
10. Insert `bruno` into `verify` between `contract` and `e2e`.

## Phase 4 — make e2e's primacy enforceable

11. `frontend/e2e/fixtures.ts`: an auto fixture (`{ auto: true }`) recording every
    `/api/*` request each test makes, and a `uniqueName()` helper built on
    `testInfo.parallelIndex`.
12. `playwright.config.ts`: a `setup` / `teardown` / `chromium` project graph.
    Playwright's docs prefer project dependencies over `globalSetup` and
    `globalTeardown`, which "lack some features". `task e2e` must never pass
    `--no-deps`, which silently skips teardown and therefore the gate.
13. `frontend/e2e/global.teardown.ts`: the operation-coverage gate. Aggregate the
    recorded requests, resolve them against the OpenAPI path templates to
    `operationId`s, and fail on any operation in `contract/openapi.json` that no
    test exercised. `/api/health*` exempt; no exemption for writes.
14. Validate the checker the way `backend/tests/test_architecture.py` validates
    its own rules — feed it a fabricated OpenAPI fragment and a fabricated call
    set and assert it names the gap. The repo's existing idiom for proving a rule
    fires without real violating code.
15. Route coverage: every `frontend/app/**/page.tsx` route is visited by at least
    one spec.

## Phase 5 — the worked example, stripped by init

16. A `todos` resource, matching the fenced snippets exactly:
    `db/migrations/V002__create_todos.sql`, `backend/app/{models,schemas,
    repositories,services,routers}/todos.py`, `backend/tests/db/test_todos.py`,
    `bruno/fullstack/todos/`, `frontend/lib/api/todos.ts`, `frontend/app/todos/`,
    `frontend/components/todo-*.tsx`, `frontend/e2e/todos.spec.ts`.
17. Add those paths to `LAYER_PATHS["template"]` in `scripts/init.py`, which
    `init` always removes. Wrap the three edits to files that stay in
    `>>> layer:template` markers: the model import in `backend/app/models/__init__.py`,
    the nav link in `frontend/app/page.tsx`, and the example's rows in each
    `CLAUDE.md` layout table.
18. Confirm `scripts/test_init.py` still passes and that a stripped tree
    regenerates the health-only contract. `scripts/init.py:next_steps()` already
    prints `task contract:update` for any app with an api layer, so the contract
    and `frontend/lib/api/schema.d.ts` are regenerated before the app's first
    commit.

The example also carries the REST conventions that were parked earlier — status
codes, `Location`, the shared problem-details `responses=` helper — because those
are only observable with a write endpoint.

## Phase 6 — the factory plugin (a different repo)

In `~/.claude/plugins/marketplaces/software-factory/`:

19. `factory/paths.py`: add `bruno/*` to `TEST_GLOBS` and to `LAYER_GLOBS["api"]`.
    The first does three things at once — unblocks the test-writer, whose write
    allowlist is exactly `TEST_GLOBS` (`guard.py:40`); blocks the builder, which
    is denied test files (`guard.py:188`); and makes Bruno requests count toward
    the acceptance-criterion check that already exists.
20. `agents/planner.md`: the "Criteria to tests" table gains Bruno — every
    criterion with an API surface gets a row in `bruno/<app>/<resource>/`.
21. `agents/test-writer.md`: add `bruno/` to the files it may change, and point it
    at the collection's existing requests to copy conventions from.
22. Optional, recommended: extend `factory/checks.py:criteria_tests` to bucket
    matching files by tier, so an api-layer criterion must have a Bruno request
    and a web-layer criterion must have a Playwright test. Today the check
    requires one test per criterion across all tiers, not one per tier.

Bruno requests carry the criterion id in `info.name`, e.g.
`name: "AC3: create invoice returns 201 and Location"`, so the existing
`mentions()` scan finds it.

## Phase 7 — done

23. `task verify`.
24. Commits: `docs:` for the decision records and `CLAUDE.md`, `chore:` for
    compose and the Taskfile, `test:` for the Bruno collection and the e2e gate,
    `feat:` for the example resource.

## Net effect

- **Template repo**: a real `todos` resource, a real Bruno chain and a real e2e
  journey, with `task verify` green and every gate proven to fire.
- **A new app**: no `todos`, a working Bruno runner, a working operation-coverage
  gate, and both `CLAUDE.md` files carrying the full worked pattern in fenced
  form.

In a fresh app the operation-coverage gate has no operations to check until the
app adds its first resource, so it passes vacuously at first and bites from the
first endpoint onward. That is the same vacuous-until-used shape
`backend/tests/test_api_contract.py` already has.

## Files the factory treats as sensitive

`compose*.yml`, `Taskfile.yml`, `*/CLAUDE.md` and `.pre-commit-config.yaml` are in
the plugin's `SENSITIVE_GLOBS` — they may change, but only with a person's
approval before merge. This plan touches all but the last, so it is not work an
unattended run can do to itself.
