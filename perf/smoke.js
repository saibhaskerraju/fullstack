// The one scenario that runs in any app, with no resource of its own.
//
// It loads the health endpoints, which exist from the first commit. That makes
// the rig itself — the executor, the thresholds, the summary and the teardown
// — proven from the first run, so the first endpoint an app adds inherits
// infrastructure that is known to work (ADR-009).

import http from "k6/http";

import { BASE_URL, scenario, summarize } from "./lib/config.js";
import { expectJsonField } from "./lib/checks.js";

export const options = scenario();

export default function () {
  expectJsonField(http.get(`${BASE_URL}/api/health`), 200, "message");
  // >>> layer:db
  expectJsonField(http.get(`${BASE_URL}/api/health/db`), 200, "database");
  // <<< layer:db
}

export function handleSummary(data) {
  return summarize(data, "smoke");
}
