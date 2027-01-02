# api layer: FastAPI

Read `decision/005-api-conventions.md` and, if the app has a database,
`decision/002-database-postgres-flyway-sqlalchemy.md`.

## Layout
| Path | Holds |
|---|---|
| `app/main.py` | `create_app()`; includes every module in `app/routers` automatically |
| `app/routers/<resource>.py` | `router = APIRouter(prefix="/api/v1/<resources>", tags=[...])`; thin handlers |
| `app/schemas/<resource>.py` | Pydantic request/response models (`<Thing>Create`, `<Thing>Update`, `<Thing>Read`) |
| `app/services/<feature>.py` | Business rules; owns the transaction; raises `app.errors` |
| `app/repositories/<resource>.py` | SQLAlchemy queries only |
| `app/models/<resource>.py` | ORM models; import each one in `app/models/__init__.py` |
| `app/db.py` | Engine, `Base`, `get_session` dependency |
| `app/errors.py` | `AppError`, `NotFoundError`, `ConflictError`, problem-details handlers |
| `app/schemas/common.py` | `Page[T]`, `PageQuery`, `Problem` |
| `app/settings.py` | Environment settings, fail fast |
| `app/telemetry.py` | Always keep (see root `CLAUDE.md`) |
| `tests/` | pytest; tests that need the database go in `tests/db/` |

## Rules
- Handlers are `async def`, annotate the return type with a schema, and use
  `Annotated[..., Depends(...)]`. Function names are unique: they become the
  OpenAPI `operationId`.
- A request flows router → service → repository. Routers never touch the
  session directly except to pass it on. `tests/test_architecture.py` checks
  what each layer imports; if it fails, move the code, not the rule.
- Functions stay under 10 branches and 30 statements (ruff). No `print`.
- Transactions: a service wraps writes in `async with session.begin():`.
- Models use SQLAlchemy 2 typed mappings (`Mapped[...]`, `mapped_column`) and
  must match the Flyway migration exactly (the drift test enforces it). Never
  call `create_all`.
- Raise `NotFoundError`/`ConflictError` (or a new `AppError` subclass with a
  status) instead of `HTTPException`.
- Request models set `model_config = ConfigDict(extra="forbid")`, so an unknown field
  answers 422 instead of being dropped.
- Lists return `Page[<Thing>Read]` and take `params: PageQuery`.
- Outbound HTTP uses `httpx.AsyncClient`. Only `app/settings.py` reads the
  environment. `task codeql` checks both.
- A service that writes logs what it did after the commit, with the id only:
  `logger.info("todo created id=%s", todo.id)` (`tests/test_architecture.py`).
- Use `logger.debug` for detail that is off by default (`LOG_LEVEL`).
- Logs carry sizes, ids and timings, never user content. Wrap expensive work in
  `tracer.start_as_current_span` (ADR-001).
- Type hints on everything; `ty` runs with every rule as an error.

## Tests

Read `decision/008-test-tiers.md`. Three tiers, in this order of authority:

```
unit (pytest)  <  integration (Bruno)  <  end-to-end (Playwright)
```

Where a higher tier proves a behaviour, that tier is authoritative and the lower
one may stay shallow. Do not prove the same thing twice.

A fourth tier, performance (k6, `task perf`), sits outside that ladder and
outside `task verify`: the tiers above answer whether a response is correct,
k6 answers how long it takes (`decision/009-performance-tier.md`).

### Unit tier: pytest
- What it owns: pure logic, and anything a real request cannot show — settings
  that fail fast, `PageParams` bounds, error-to-status mapping, a service's
  branches.
- `pytest` + `httpx.AsyncClient` via the `client` fixture; mark async modules
  with `pytestmark = pytest.mark.anyio`.
- Database tests use the `session` fixture from `tests/db/conftest.py`: each
  test runs in a transaction that is rolled back, against a real Postgres
  migrated by Flyway. Do not mock the database.
- `task test` fails below 80% coverage (`pytest --cov` in the dev container).
  Bruno, Playwright and k6 count towards neither limit.
- Name tests `test_<what>_<condition>_<expected>`; docstring starts with the
  acceptance criterion id, e.g. `"""AC3: ..."""`.

### Integration tier: Bruno
- What it owns: every endpoint x every documented status code, over a real
  socket into the production container — the status code itself, `Location` on
  create, `application/problem+json` on every error, the `Page` envelope, and a
  database constraint surfacing as 409. `pytest` drives the ASGI app in process
  and can show none of these.
- One `.yml` per request in `bruno/<app>/<resource>/`, OpenCollection YAML, in
  `seq` order so the folder runs as a chain: create, get, list, patch, get
  again, delete, get 404, then the negative cases.
- **Every request asserts.** A request with no assertions passes as long as it
  got a response. Prefer declarative `runtime.assertions`; use
  `runtime.scripts` with `type: tests` only where the check needs logic, and
  `type: after-response` with `bru.setVar` to chain an id into later requests.
- `info.name` starts with the acceptance criterion id, e.g.
  `name: "AC3: create invoice returns 201 and Location"`.
- **Every request also asserts `res.responseTime` against
  `{{max_response_ms}}`**, which both environments define.
  `tests/test_bruno_collection.py` fails if one does not. It is a tripwire for
  an endpoint that has collapsed, deliberately loose because a cold container's
  first request is always slow — not a latency target, and not a percentile:
  Bruno asserts per request and never across a run.
- A collection-level or folder-level script would cover a new request without
  it being touched, but `usebruno/cli` does not honour one in the
  OpenCollection YAML format; four placements were measured and none ran. Put
  the assertion in the request.
- Run it with `task bruno`, which brings up its own stack and tears it down
  with its volumes. Never point it at a stack another tier is using.

### Performance tier: k6

Read `decision/009-performance-tier.md`. One script per resource at the root of
`perf/`; `task perf` runs every `perf/*.js`, so a new script needs no wiring.
`perf/smoke.js` loads the health endpoints and runs in any app.

- **Import the shape, do not declare it.** `perf/lib/config.js` owns the
  executor, the thresholds and the summary; `lib/data.js` owns unique test data;
  `lib/checks.js` owns the checks.
- **Arrival rate, never a fixed pool of virtual users.** A pool waits for its
  responses, so a slowdown reduces offered load and the system flatters itself.
- **Unique data per virtual user and iteration**, via `uniqueText()`. A shared
  value on a column with a unique constraint measures the constraint and fills
  the error rate with 409s that look like a fault.
- **Separate scenarios for reads and writes**, tagged. Averaging them describes
  neither.
- **Clean up what an iteration creates.** The stack is thrown away afterwards,
  but a scenario that only grows the table ends up measuring the table.
- **Never fake a response.** k6 hits the API in its production image, as every
  tier above the unit tier does.
- **A person decides when to add a scenario.** Do not add one because a spec or
  an acceptance criterion names a speed target, and do not count one as that
  criterion's test: no gate runs it. There is no coverage gate here on purpose.
- Thresholds are wide by default and catch only a collapse. A real target is
  written from an observed baseline; once written, it is met by making the
  system faster, never by moving the number.

```js
// perf/<resources>.js
import http from "k6/http";

import { BASE_URL, scenario, summarize } from "./lib/config.js";
import { expectJsonField, expectStatus } from "./lib/checks.js";
import { uniqueText } from "./lib/data.js";

const JSON_HEADERS = { headers: { "Content-Type": "application/json" } };
const base = scenario();

export const options = {
  ...base,
  scenarios: {
    reads: { ...base.scenarios.steady, exec: "readPath", tags: { path: "read" } },
    writes: {
      ...base.scenarios.steady,
      exec: "writePath",
      tags: { path: "write" },
      rate: Math.max(1, Math.round(base.scenarios.steady.rate / 10)),
    },
  },
};

export function readPath() {
  expectJsonField(http.get(`${BASE_URL}/api/v1/<resources>?limit=20`), 200, "items");
}

export function writePath() {
  const body = JSON.stringify({ <field>: uniqueText("perf") });
  const created = http.post(`${BASE_URL}/api/v1/<resources>`, body, JSON_HEADERS);
  if (!expectJsonField(created, 201, "id")) {
    return;
  }
  const url = `${BASE_URL}/api/v1/<resources>/${created.json("id")}`;
  expectStatus(http.patch(url, JSON.stringify({ <field>: true }), JSON_HEADERS), 200);
  expectStatus(http.del(url), 204);
}

export function handleSummary(data) {
  return summarize(data, "<resources>");
}
```

No gate lints or formats `perf/*.js`: prettier and eslint are scoped to
`frontend/`, and prettier runs from an image the web layer owns. Match the
style of the files already there.

## After changing the API
Run `task contract:update` and commit `contract/openapi.json` (and the
frontend's `lib/api/schema.d.ts` when the app has a web layer).
