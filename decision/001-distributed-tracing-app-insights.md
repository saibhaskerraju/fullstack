# ADR-001: Distributed tracing with Azure Application Insights (OpenTelemetry)

Date: 2026-10-27
Status: Accepted

## Context

The application is two services sharing one Application Insights resource:

- **frontend** — Next.js (browser SPA + server-side `/api/*` proxy to the backend)
- **backend** — FastAPI, which may later call downstream HTTP services

We need to answer "what happened to this one user action?" across both
services from a single query — e.g. a slow request must be attributable to
the browser, the proxy hop, the FastAPI handler, or a downstream dependency.
Before this change the backend emitted nothing, the browser SDK emitted
telemetry with no service identity, and telemetry from the two sides had no
shared identifier.

Constraints carried over from earlier decisions:

- Nothing environment-specific is baked into Docker images at build time
  (ADR for the frontend `/config` route). Config is read at runtime from env.
- Telemetry is sent directly to Azure from each tier; it is **not** relayed
  through the backend.
- Local developers must be able to filter their own noise out of shared data.

## Decision

Use **W3C Trace Context** propagation end-to-end and **OpenTelemetry
resource/semantic attributes** to identify each service, exported by the
Azure Monitor SDKs:

| Tier | SDK | How identity/attributes are set |
|---|---|---|
| Browser | `@microsoft/applicationinsights-web` (classic JS SDK, no OTel resource concept) | Telemetry initializer sets `ai.cloud.role`, `ai.cloud.roleInstance` tags and a `deployment.environment` custom property. Values come from `/config`. |
| Backend | `azure-monitor-opentelemetry` distro + `opentelemetry-instrumentation-fastapi` | `Resource` attributes from env via `settings.py`; a `SpanProcessor` and the logging record factory stamp `deployment.environment` on every span and log. |

Correlation mechanics:

1. The browser SDK (`enableCorsCorrelation`, `enableRequestHeaderTracking`)
   adds a `traceparent` header to every `fetch` to `/api/*`.
2. The Next.js proxy (`proxy.ts`, `NextResponse.rewrite`) forwards request
   headers unchanged, so `traceparent` reaches FastAPI.
3. `FastAPIInstrumentor` extracts it: the server span's trace id becomes
   `operation_Id`, and the browser's span id becomes `operation_ParentId`.
4. Everything the backend does inside that request — `logging` calls, outbound
   `httpx`/`requests` (auto-instrumented) — inherits the same trace id and the
   backend forwards `traceparent` downstream.
<!-- >>> layer:db -->
5. Each database query is a `dependencies` row inside the request
   (`app/query_tracing.py`), with the SQL text and its placeholders. Values are
   never sent, not even in the message of a failed query. That is why it uses
   SQLAlchemy's events: OpenTelemetry's SQLAlchemy package does not support
   SQLAlchemy 2.1, and its psycopg package sends Postgres's error text, which
   quotes the refused value.
<!-- <<< layer:db -->

`backend/tests/test_telemetry.py` proves this on every `task test`, by reading
what the backend sends to a stand-in for Application Insights.

Verified on 2026-10-27: a request sent with
`traceparent: 00-aaaa…-bbbb…-01` produced a `requests` row with
`operation_Id = aaaa…` and `operation_ParentId = bbbb…`, and its log line in
`traces` carried the same `operation_Id`.

A full browser-originated trace (extension-free browser) looks like this for
one `GET /api/health` call from the page:

```
18:15:12  pageView    fullstack.frontend  "Fullstack"                              146 ms
18:15:12  trace       fullstack.frontend  [Frontend] App Insights initialized
18:15:28  trace       fullstack.frontend  [Frontend] sending GET /api/health
18:15:28  dependency  fullstack.frontend  GET /api/health                           30 ms
18:15:28  trace       fullstack.frontend  [Frontend] GET /api/health response received in 35 ms
```

All rows share one `operation_Id`. There is intentionally no backend `request`
row here: `/api/health` is excluded from server spans (see Consequences). Any
other route — e.g. `GET /` — produces the backend `request` row and its
`[Backend]` trace rows as well, with the backend request's
`operation_ParentId` equal to the browser dependency's `id`.

### Application logs as `traces`

Both tiers export their log lines to the `traces` table so a single
`operation_Id` shows code-level events alongside spans:

- Backend: the Azure Monitor distro attaches a `LoggingHandler` to the root
  logger; every `logging` call inside a request inherits its trace context.
- Frontend: `lib/log.ts` is the only logging entry point. It writes to the
  console and to a pluggable sink; `AppInsightsProvider` registers
  `appInsights.trackTrace()` as the sink once the SDK is initialised. Lines
  logged before that are buffered and replayed, so startup messages are kept.
  `lib/api/request-log.ts` logs every API call, so no page can forget to.
  Severity maps `debug/info/warn/error` →
  `Verbose(0)/Information(1)/Warning(2)/Error(3)`.

`LOG_LEVEL` (`DEBUG`, `INFO`, `WARNING` or `ERROR`) sets the least serious line
that each tier writes and sends. The loggers do the filtering: Python's
`logging` in the backend, `loglevel` in the browser, because App Insights'
`loggingLevelConsole` and `loggingLevelTelemetry` only cover the SDK's own
errors. It does not affect requests, dependencies or page views. At `WARNING`,
successful API calls and writes leave no log line.

Log content policy: lines record **sizes and timings, never user content** (`sending GET /api/health`), because `traces` is retained
in Azure. Recording user content, if ever needed,
must be a separate explicit decision (dedicated `customEvents`, hashing or
truncation, retention review).

### `operation_Id` as the correlation ID

`operation_Id` is the W3C `trace-id` and is what Application Insights means
by "correlation". It is the right value to quote as *the* correlation ID,
with one scoping caveat observed in this app:

- The browser SDK reuses the **page view's** operation id for every fetch and
  log line on that page until the page reloads. Three calls from one
  tab produce three backend `requests` rows with the **same** `operation_Id`.
- The per-call key is therefore the span id: `dependencies.id` (browser)
  == `requests.operation_ParentId` (backend), and `requests.id` for the
  backend's own children.
- Frontend `traces` rows have `operation_ParentId` = the page view, not the
  fetch; correlating a frontend log line to one specific call uses
  `operation_Id` + timestamp.

If a strict per-call id is ever required outside App Insights (e.g.
returned in the response body for support tickets), the backend should expose
its span id or mint an explicit `X-Correlation-ID` header rather than
changing how `operation_Id` is assigned.

### Two layers: auto-instrumentation and manual spans

`backend/app/telemetry.py` is deliberately limited to the **foundation** — the
things that must be correct once and should never be hand-written per
endpoint:

- The server span for each request, created by `FastAPIInstrumentor`. It
  extracts the incoming `traceparent` (including sampling flag and
  `tracestate`), records status code and unhandled exceptions, and honours the
  `/api/health` exclusion. Rewriting this by hand is where correlation bugs
  come from.
- Outbound `httpx`/`requests` calls as `dependencies`, with `traceparent`
  forwarded, so downstream services appear on the Application Map.
- Service identity (`Resource`), the `deployment.environment` stamp, and the
  logging export.

What this layer **cannot** do is explain where time goes *inside* a request.
A single 2 000 ms `requests` row is useless once a handler has distinct
stages (validation, fetch, transform, …). That is the job of **manual spans**,
written in the handler with `tracer.start_as_current_span` (as a `with` block
or the decorator form):

```python
tracer = trace.get_tracer(__name__)

with tracer.start_as_current_span("pipeline.stage") as span:
    result = await run_stage(input)
    span.set_attribute("pipeline.items", len(result))
```

`start_as_current_span` picks up the active context, so the span nests under
the FastAPI server span and inherits the browser's `operation_Id` with no
extra plumbing; it is exported as an `InProc` `dependencies` row and its
attributes land in `customDimensions`. The expected end-to-end view then
reads: request 2 000 ms → `pipeline.stage-a` 40 ms / `pipeline.stage-b`
60 ms / `pipeline.stage-c` 1 850 ms.

Rules for manual spans:

- Do not replace the instrumentor's request span with a manual one.
- Do not wrap an already auto-instrumented call (an `httpx` request) in
  another span; it produces two rows for one call.
- A span must answer "where did the time go" or "why did this fail";
  trivial code paths do not get one — spans are billed ingestion.
- Attributes carry sizes, counts and timings, never user content
  (same policy as log lines).

## Environment variables and what each one means

The same key set exists in `backend/.env`, `backend/.env.local`,
`frontend/.env` and `frontend/.env.local`. `.env` is the git-tracked template
(secrets empty); `.env.local` is gitignored and holds real values.

| Variable | OTel attribute | App Insights field | Meaning / why it matters |
|---|---|---|---|
| `OTEL_SERVICE_NAMESPACE` | `service.namespace` | first half of `cloud_RoleName` | Groups services that belong to one system. Both tiers use `fullstack`, so `cloud_RoleName startswith "fullstack."` selects the whole app in a shared resource. |
| `OTEL_SERVICE_NAME` | `service.name` | second half of `cloud_RoleName` (`<namespace>.<name>`; falls back to `<name>` if namespace is unset) | Identifies the logical service. `backend` / `frontend`. This is the node name on the Application Map and the primary "which service" filter. Microsoft requires distinct cloud role names when several services share one resource. |
| `OTEL_SERVICE_INSTANCE_ID` | `service.instance.id` | `cloud_RoleInstance` | Identifies one running copy of the service. Backend: empty → container hostname, so each replica is distinguishable. Frontend: fixed `local`, because per-user browsers are not meaningful instances. |
| `ENV_MODE` | `deployment.environment` | `customDimensions["deployment.environment"]` | Separates `prd` from `local` (developer machines) in the same resource. The templates say `local`; set `prd` where the app is deployed. Not a first-class column: App Insights only promotes `service.namespace`, `service.name`, `service.instance.id` and `service.version` to columns, so this is attached per span/log/envelope instead. |
| `LOG_LEVEL` | — | lowest `severityLevel` in `traces` | How much detail the logs carry. Set the same value in both tiers. |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | — | ingestion target | Which App Insights resource receives telemetry. Both tiers point at the same resource so traces join. Required in the backend; the frontend disables telemetry (with a `[Frontend]` warning) when it is empty. |

Standard OTel variables deliberately **not** used:

- `OTEL_RESOURCE_ATTRIBUTES` — would also work for the backend, but a flat
  comma-separated string is harder to validate than explicit required
  settings, and the frontend has no OTel SDK to read it anyway. Explicit keys
  keep both tiers symmetrical.
- `service.version` → `application_Version` — explicitly deferred; there is
  no release/versioning scheme to populate it yet. Add when images are tagged.

## Log prefixes vs. cloud role names

Every stdout log line is prefixed `[Backend]` / `[Frontend]` for humans
reading `docker logs` or the browser console. These prefixes are **not** the
filtering mechanism in App Insights — `cloud_RoleName` is. Both are kept
because they serve different readers.

Backend implementation note: the prefix is applied through
`logging.setLogRecordFactory`, so it reaches uvicorn, app and SDK loggers and
is visible in the `traces` table too; uvicorn's access formatter ignores
`%(message)s`, so its format string is overridden separately.

## Querying

```kusto
// Everything from this app in production
union requests, dependencies, traces, exceptions, pageViews
| where cloud_RoleName startswith "fullstack."
| where customDimensions["deployment.environment"] == "prd"

// One page visit end to end (spans + log lines from both tiers)
union requests, dependencies, traces, pageViews
| where operation_Id == "<id>"
| project timestamp, itemType, cloud_RoleName, name, duration, message, severityLevel
| order by timestamp asc

// One specific call: start from the browser dependency span id
let callId = "<dependencies.id>";
union (dependencies | where id == callId),
      (requests | where operation_ParentId == callId),
      (traces | where operation_ParentId in ((requests | where operation_ParentId == callId | project id)))
| order by timestamp asc

// Only warnings and errors from either tier
traces
| where cloud_RoleName startswith "fullstack." and severityLevel >= 2
```

Note: the Azure MCP Server's `monitor_resource_log_query` tool currently
mangles commas in KQL (e.g. `project a, b` fails); when querying through it,
fetch whole rows and select columns client-side.

## Consequences

Positive:

- One `operation_Id` ties browser → proxy → FastAPI → downstream.
- Application Map shows named nodes (`fullstack.frontend` → `fullstack.backend`).
- Identity and environment are runtime configuration, so one image serves
  every environment, consistent with the no-bake-at-build rule.
- Local developer traffic can be excluded with one `where` clause.

Negative / limitations:

- Browser telemetry is blocked by common ad/privacy blockers
  (`ERR_BLOCKED_BY_CLIENT` on `*.in.applicationinsights.azure.com`). The
  `traceparent` header is still attached (it is set synchronously on the
  request), so the backend half of the trace still arrives; only the
  browser's own rows (page views, dependencies, `[Frontend]` traces) are
  missing. Confirmed empirically: identical code produced zero frontend rows
  from an extension-laden Chrome profile and a complete trace from an
  extension-free browser. Testing must use a clean profile.
- Frontend log lines go to Azure as well as the console, so `log.*` calls are
  billed telemetry and must stay low-volume and free of user content.
- Frontend log lines are attached to the page-view operation, not to the
  individual fetch (see "`operation_Id` as the correlation ID").
- The backend keeps about 5 traces a second by default and does not look at
  what the browser decided, so in busy periods some browser calls have no
  backend rows. `OTEL_TRACES_SAMPLER=always_on` in the backend's environment
  keeps everything, at a higher ingestion cost.
- An unhandled error is sent with its message, and a Postgres message can quote
  a value. Services must map the database errors they expect to an `AppError`.
- The Next.js proxy itself emits no span; it appears only implicitly as the
  gap between the browser dependency and the backend request. Server-side
  Next instrumentation (`@azure/monitor-opentelemetry` in `instrumentation.ts`)
  would add it and is a candidate follow-up.
- `deployment.environment` lives in `customDimensions`, which is slower to
  filter than a first-class column and must be added to every custom
  telemetry call by hand.
- `/api/health` is excluded from server spans to keep the 30 s compose
  healthcheck out of `requests`; health failures therefore do not appear
  as failed requests.
- The FastAPI instrumentor emits `http send`/`http receive` ASGI sub-spans
  (three 0 ms `dependencies` rows per request). Acceptable noise for now;
  can be removed with `exclude_spans=["send", "receive"]`.
- The backend requires the connection string and OTel identity at startup;
  a missing value is a hard failure by design.

## Related

- `backend/app/telemetry.py`, `backend/app/settings.py`
- `frontend/components/app-insights-provider.tsx`, `frontend/app/config/route.ts`,
  `frontend/lib/log.ts`, `frontend/lib/api/`
- `compose.azure-mcp.yml` — Azure MCP Server used to query this telemetry
  (`monitor_resource_log_query`) from editors.
