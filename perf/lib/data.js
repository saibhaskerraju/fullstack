// Test data that no two virtual users can collide on.
//
// Concurrent writes to a column with a unique constraint otherwise measure the
// constraint, not the endpoint (ADR-009). k6's execution module is the
// documented source for this; the older `__VU` and `__ITER` globals are
// discouraged.

import exec from "k6/execution";

/**
 * A string unique to this virtual user, iteration and call within the run.
 *
 * `idInTest` is unique across the whole test, not just the scenario, so two
 * scenarios running at once cannot produce the same value.
 */
export function uniqueText(prefix) {
  const vu = exec.vu.idInTest;
  const iteration = exec.scenario.iterationInTest;
  return `${prefix}-${vu}-${iteration}-${counter()}`;
}

let calls = 0;
const counter = () => (calls += 1);
