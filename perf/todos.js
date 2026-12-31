// Worked example, removed by `task init`: a resource under load.
//
// The pattern a new resource copies. `backend/CLAUDE.md` carries it in prose
// too, because this file does not survive into an app.
//
// Two scenarios, because reads and writes have different profiles and averaging
// them together describes neither. Each is tagged, so the summary and any
// threshold can address one without the other.

import http from "k6/http";

import { BASE_URL, scenario, summarize } from "./lib/config.js";
import { expectJsonField, expectStatus } from "./lib/checks.js";
import { uniqueText } from "./lib/data.js";

const JSON_HEADERS = { headers: { "Content-Type": "application/json" } };

const base = scenario();

export const options = {
  ...base,
  scenarios: {
    reads: {
      ...base.scenarios.steady,
      exec: "readPath",
      tags: { path: "read" },
    },
    writes: {
      ...base.scenarios.steady,
      exec: "writePath",
      tags: { path: "write" },
      // A tenth of the read rate: writes cost more and this is a template
      // baseline, not a capacity plan.
      rate: Math.max(1, Math.round(base.scenarios.steady.rate / 10)),
    },
  },
};

/** List, the cheapest read, and the one a screen does on every visit. */
export function readPath() {
  expectJsonField(http.get(`${BASE_URL}/api/v1/todos?limit=20`), 200, "items");
}

/**
 * The full write journey: create, read back, update, delete.
 *
 * The title is unique per virtual user and iteration. `title` carries a unique
 * constraint, so a shared title would measure the constraint rather than the
 * endpoint, and would leave 409s in the error rate that look like a fault.
 */
export function writePath() {
  const body = JSON.stringify({ title: uniqueText("perf") });
  const created = http.post(`${BASE_URL}/api/v1/todos`, body, JSON_HEADERS);
  if (!expectJsonField(created, 201, "id")) {
    return;
  }
  const url = `${BASE_URL}/api/v1/todos/${created.json("id")}`;
  expectStatus(http.get(url), 200);
  expectStatus(
    http.patch(url, JSON.stringify({ done: true }), JSON_HEADERS),
    200,
  );
  // Delete what this iteration made: the stack is thrown away afterwards, but a
  // scenario that only grows the table measures the table, not the endpoint.
  expectStatus(http.del(url), 204);
}

export function handleSummary(data) {
  return summarize(data, "todos");
}
