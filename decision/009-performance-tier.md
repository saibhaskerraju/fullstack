# ADR-009: A performance tier, outside the definition of done

Date: 2026-12-31
Status: Accepted

## Context

ADR-008 states three test tiers and gives each one a behaviour to own. None of
them measures how long anything takes. Every assertion in the template is a
yes or no: a status code, a body shape, a visible element. An endpoint that
answers correctly in four seconds passes every gate this repo has.

Two cheap options were considered and rejected as the measurement.

Bruno can assert `res.responseTime` per request, but only per request: it has
no way to aggregate across a run, so it cannot express "95% of requests finish
under 200ms". Its `--parallel` flag was measured on this repo's own collection
and parallelises *requests*, not iterations, so a chained request fired before
the request it depends on: 15 of 24 passed where the sequential run passed
24 of 24. Bruno therefore cannot generate held concurrency either.

A Node-based harness computing percentiles from `res.responseTime` was
rejected for the same reason k6 exists: the process generating the load would
also be running the assertions, so above a few hundred concurrent requests it
measures its own event loop.

## Decision

A fourth tier, **performance**, run by **k6** (`grafana/k6:2.4.0`) from scripts
in `perf/`. It is deliberately **not** part of `task verify`.

| Tier | Runs in | Owns | Does not try to prove |
|---|---|---|---|
| Performance (k6) | `task perf` | Latency percentiles, throughput and error rate under held concurrent load | That a response is correct |

### Why it is outside `task verify`

Performance figures depend on the machine, its other load and the state of the
Docker cache. A percentile threshold on a shared CI runner fails for reasons
that have nothing to do with the change under review, and a gate that fails at
random is a gate people learn to re-run. `task verify` stays a decision about
the change; `task perf` answers a question about the system.

It runs on demand, and on a schedule against the default branch, where
consecutive runs on comparable hardware make a trend worth reading.

### Load is applied by arrival rate, not by virtual users

Scenarios use k6's `constant-arrival-rate` executor. A fixed number of virtual
users each wait for their response, so when the system slows down the offered
load *falls* and the system flatters itself. An arrival rate keeps sending N
requests a second regardless, so a slowdown shows up as a queue — which is what
happens when real users arrive on a schedule the server does not control.

### Thresholds start by reporting, not by failing

The template has no latency target, and a number invented today would become a
rule nobody can defend tomorrow. Scripts ship with thresholds read from the
environment and set wide enough to catch only a collapse. Real values are
written from an observed baseline, per endpoint, once one exists.

Once a threshold states a real target, ADR-006's rule applies to it in full: it
is raised by making the system faster, never by moving the number.

One threshold is not about latency and is not negotiable: the `checks` rate. A
failed k6 check does not fail a run on its own, so without it a response that
arrives quickly with the wrong body is reported as fast and the run passes.

### Rules for a scenario

- **The stack is real.** k6 runs against the API in its production image.
  Faking a response at the client, as `mock_network` and its equivalents do,
  measures the client. ADR-008 already bans this for Playwright; it holds here.
- **`task perf` brings up its own stack and tears it down with its volumes.** A
  load run leaves thousands of rows behind, and a later tier asserts an empty
  state.
- **Test data is unique per virtual user and iteration**, from the
  `k6/execution` module (`exec.vu.idInTest`, `exec.scenario.iterationInTest`);
  the older `__VU` and `__ITER` globals are discouraged. Concurrent writes to a
  column with a unique constraint otherwise measure the constraint.
- **Scenario shape and thresholds come from `perf/lib/config.js`**, so the house
  style is a function call rather than a convention each new script must
  remember.
- **A person decides when to add a scenario**, not a spec. No gate runs one, so
  it never counts as the test of an acceptance criterion. There is deliberately
  no coverage gate here: a gate that demands a scenario per operation produces
  scenarios written to satisfy the gate.

### Percentiles

A percentile is the value below which that share of requests fall: p50 is the
median, p95 the value 95% come in under. The mean is not a substitute — five
requests in a hundred taking two seconds move a 50ms mean to 147ms, which reads
as acceptable, while p95 shows the two seconds plainly.

**Percentiles do not compose.** Five calls each with p95 = 100ms do not make a
page with p95 = 100ms, because the chance that at least one lands in its own
tail is far higher than the chance a single one does. A per-endpoint figure and
a per-journey figure are different measurements, and a journey needs its own
scenario rather than arithmetic on the endpoints.

### Bruno keeps a tripwire, not a measurement

Each request in `bruno/` asserts `res.responseTime` against a deliberately loose
ceiling. It catches an endpoint that has collapsed, inside a gate that already
runs. It is not a percentile and is not treated as one.

## Consequences

- `task verify` is unchanged, in content and in duration. Nothing was added to
  the definition of done.
- A new app gets the whole rig — config, data generators, the compose service,
  the task — and can only load the health endpoints until it adds a resource.
  `perf/smoke.js` exercises those, so the rig itself is proven from the first
  run, and the first endpoint inherits working infrastructure.
- The first real threshold is a decision someone has to make. Until then
  `task perf` reports and does not fail, which is honest about what the numbers
  are worth rather than pretending to a target.
- Real traffic remains the better measurement where it exists. The telemetry in
  `backend/app/telemetry.py` records request duration per endpoint and
  percentiles are native to the backend it reports to; it stays off until
  `APPLICATIONINSIGHTS_CONNECTION_STRING` is set. Synthetic load answers what
  the system does under load that was invented; telemetry answers what it does
  under the load it has.
