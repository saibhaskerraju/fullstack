# ADR-008: Three test tiers, and which one owns what

Date: 2026-12-31
Status: Accepted

## Context

The template has three kinds of test and, until now, no stated order between
them or division of labour. Nothing said which tier should prove a given
behaviour, so all three drift towards proving the same things: slowly, three
times, and with three chances to disagree.

Two gaps made that worse. The Bruno collection in `bruno/` was run by nothing —
no task, no compose service, no CI step — and its one request asserted nothing,
so a request that returned any response at all passed. And end-to-end coverage
was not measured at all: ADR-006 excludes Playwright from the coverage
thresholds by design, and nothing replaced it, so an endpoint could exist and be
reachable from no screen without any gate noticing.

## Decision

Three tiers, in this order of authority — unit, then integration, then
end-to-end — of which an app has those its layers give it:

| Tier | Runs in | Owns | Does not try to prove |
|---|---|---|---|
| Unit | `task test` | Pure logic, and the states a running stack cannot reach honestly. Each layer's `CLAUDE.md` lists its own | Anything a real request can demonstrate |
<!-- >>> layer:api -->
| Integration (Bruno) | `task bruno` | Every endpoint x every documented status code, over a real socket into the production container: status codes, `Location`, `application/problem+json`, the pagination envelope, database constraints surfacing as 409 | UI behaviour |
<!-- <<< layer:api -->
<!-- >>> layer:web -->
| End-to-end (Playwright) | `task e2e` | Every UI action that reaches the database, and the full create-read-update-delete journey | Edge-case matrices |
<!-- <<< layer:web -->

**The authority rule.** Lower tiers are not deleted, but where a higher tier
proves a behaviour, the higher tier is authoritative and the lower one may stay
shallow. This is what keeps three suites from becoming three copies.

<!-- >>> layer:api -->
All three answer whether a behaviour is correct. ADR-009 adds a fourth tier,
performance, which answers how long it takes; it is run by `task perf` and is
deliberately outside `task verify`, so it is not one of the tiers above.
<!-- <<< layer:api -->

`task verify` runs them cheapest-first, so a failure is diagnosed at the layer
where it is easiest to read:

- `check` — the static gates
- `test` — the unit tier
<!-- >>> layer:api -->
- `contract`, then `bruno` — the integration tier
<!-- <<< layer:api -->
<!-- >>> layer:web -->
- `e2e` — the end-to-end tier
<!-- <<< layer:web -->

<!-- >>> layer:api -->
`contract` stays ahead of `bruno` because Bruno's asserts are written against the
committed OpenAPI document; a stale contract must fail before the asserts that
depend on it.
<!-- <<< layer:api -->

<!-- >>> layer:api -->
### Integration tests (Bruno)

- The collection in `bruno/` is run by `task bruno`, from the official
  `usebruno/cli` image. Its entrypoint is already `bru` and it expects the
  collection at `/bruno`, so there is no Dockerfile, no `package.json` and no
  lockfile to keep.
- `task bruno` brings up its own stack — Postgres, Flyway and the API, with no
  frontend — and tears it down with its volumes. Rows it creates therefore cannot
  break the empty-state assertions of a later tier.
- Every request asserts. A request without assertions passes as long as it got a
  response, which is worse than no request at all.
- Requests carry the acceptance criterion id in `info.name`, e.g.
  `name: "AC3: create invoice returns 201 and Location"`, so the factory's
  criterion check finds them.
<!-- <<< layer:api -->

<!-- >>> layer:web -->
### End-to-end tests (Playwright)

- **Operation coverage replaces line coverage as the e2e measure.** An auto
  fixture records every `/api/*` request each test makes; a teardown project
  resolves them to `operationId`s and fails the run on any operation in
  `contract/openapi.json` that no test exercised. Writes have no exemption.
  <!-- >>> layer:api -->
  `/api/health` and `/api/health/db` are exempt: the compose healthcheck calls
  them, not a user.
  <!-- <<< layer:api -->
- **`page.route()` must not intercept the app's own `/api/*` routes.** Playwright's
  own guidance is to mock third-party dependencies only — "only test what you
  control". Mocking our own backend would remove the one thing this tier exists
  for. Genuine third parties may be mocked.
  <!-- >>> layer:api -->
  Error states that need a failing backend therefore stay in the unit tier, where
  they are deterministic.
  <!-- <<< layer:api -->
- **Test data is namespaced per worker**, from `testInfo.parallelIndex`.
  Playwright isolates the browser context for every test but never the database,
  and `compose.yml` keeps a persistent volume, so parallel tests that write will
  collide otherwise. List assertions never assert absolute counts.
- **Each passing test leaves a picture of its last screen** in
  `frontend/test-results/screens/`, which is not committed. Assertions cannot see
  an overlapping or unstyled layout; a reviewer can. The pictures are not compared
  with earlier ones: that would fail on every intended change.
- Setup and teardown use project dependencies, not `globalSetup` and
  `globalTeardown`, which Playwright documents as lacking features. `task e2e`
  never passes `--no-deps`, which would silently skip teardown and so the gate.
<!-- <<< layer:web -->

### What this does not change

The coverage thresholds in ADR-006 stand: 80% of the backend and 80% of the
frontend, measured by `task test` alone. Bruno and Playwright run out of process
against the production image and contribute nothing to either number, as
end-to-end tests already did not.
<!-- >>> layer:api -->
k6 does not either, for the same reason.
<!-- <<< layer:api -->

## Consequences

- A behaviour has one home. A reviewer can say "this belongs a tier up" and point
  at a rule rather than a preference.
<!-- >>> layer:web -->
<!-- >>> layer:api -->
- An endpoint that exists but is reachable from no screen fails `task e2e`. That
  is a real class of bug the previous gates could not see.
<!-- <<< layer:api -->
- The e2e suite grows with acceptance criteria and screens rather than with
  components, and it stays affordable because the unit tier keeps the states a
  browser cannot reach honestly.
<!-- <<< layer:web -->
<!-- >>> layer:api -->
- `task verify` gains a stack boot for Bruno. The subset stack and the
  frontend's absence from it keep that cheaper than the end-to-end boot.
<!-- >>> layer:web -->
- In a new app the operation-coverage gate has nothing to check until the first
  resource exists, so it passes until then and bites from the first endpoint
  onward — the same shape `backend/tests/test_api_contract.py` already has.
- An error state that can only be reached by a failing backend is proven in the
  unit tier and nowhere else. That is accepted: the alternative is either a mock
  inside an end-to-end test or stopping a container that other tests are using.
<!-- <<< layer:web -->
<!-- <<< layer:api -->
