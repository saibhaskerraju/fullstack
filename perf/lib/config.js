// Scenario shape, thresholds and the end-of-test summary, in one place.
//
// Read `decision/009-performance-tier.md`. A script imports `scenario()` and
// `summarize()` rather than declaring its own, so the house style is a function
// call instead of a convention each new script has to remember.

const env = (name, fallback) =>
  __ENV[name] === undefined ? fallback : __ENV[name];
const num = (name, fallback) => Number(env(name, fallback));

export const BASE_URL = env("BASE_URL", "http://api-served:8000");

/**
 * Options for a scenario that holds a constant arrival rate.
 *
 * Arrival rate, not virtual users: a fixed pool of VUs each waits for its
 * response, so when the system slows down the offered load falls and the
 * system flatters itself. An arrival rate keeps sending, so a slowdown shows
 * up as a queue — which is what happens when real users arrive on a schedule
 * the server does not control (ADR-009).
 *
 * Every number is overridable from the environment, so the same script runs as
 * a ten-second smoke locally and a long run on a schedule.
 */
export function scenario(overrides = {}) {
  const rate = overrides.rate ?? num("PERF_RATE", 20);
  return {
    scenarios: {
      steady: {
        executor: "constant-arrival-rate",
        rate,
        timeUnit: "1s",
        duration: overrides.duration ?? env("PERF_DURATION", "20s"),
        // Enough VUs that the rate can be met while responses are in flight.
        preAllocatedVUs: overrides.preAllocatedVUs ?? num("PERF_VUS", rate * 2),
      },
    },
    thresholds: thresholds(overrides.thresholds),
    summaryTrendStats: ["avg", "min", "med", "p(90)", "p(95)", "p(99)", "max"],
  };
}

/**
 * Thresholds wide enough to catch a collapse and nothing subtler.
 *
 * The template has no latency target, and a number invented today becomes a
 * rule nobody can defend tomorrow. Real values are written from an observed
 * baseline, per endpoint (ADR-009). Once one states a real target, ADR-006
 * applies: it is met by making the system faster, never by moving the number.
 */
function thresholds(overrides = {}) {
  return {
    http_req_failed: [`rate<${num("PERF_MAX_ERROR_RATE", 0.01)}`],
    http_req_duration: [`p(95)<${num("PERF_P95_MS", 5000)}`],
    // A failed check does not fail a k6 run on its own — only a threshold does.
    // Without this, a 200 carrying the wrong body would be reported as fast and
    // the run would pass.
    checks: [`rate>${num("PERF_MIN_CHECK_RATE", 0.99)}`],
    ...overrides,
  };
}

/**
 * Write the percentile table k6 prints, plus the raw summary for diffing runs.
 *
 * `handleSummary` replaces the discouraged `--summary-export`. Returning
 * `stdout` keeps k6's own report; the JSON file is what a later run is
 * compared against.
 */
export function summarize(data, name) {
  const out = {};
  out[`results/${name}.json`] = JSON.stringify(data, null, 2);
  out.stdout = percentileTable(data);
  return out;
}

function percentileTable(data) {
  const rows = Object.entries(data.metrics)
    // Submetrics carry a `{tag:value}` suffix and repeat their parent's
    // numbers; the parent row is the one to read.
    .filter(
      ([key, m]) =>
        m.type === "trend" && key.startsWith("http_req") && !key.includes("{"),
    )
    .map(([key, metric]) => {
      const v = metric.values;
      return [
        key.padEnd(28),
        fmt(v.med),
        fmt(v["p(90)"]),
        fmt(v["p(95)"]),
        fmt(v["p(99)"]),
        fmt(v.max),
      ].join(" ");
    });
  const header = ["metric".padEnd(28), "med", "p90", "p95", "p99", "max"]
    .map((cell, i) => (i === 0 ? cell : cell.padStart(9)))
    .join(" ");
  return ["", header, ...rows, ""].join("\n");
}

const fmt = (ms) =>
  ms === undefined ? "-".padStart(9) : `${ms.toFixed(1)}ms`.padStart(9);
