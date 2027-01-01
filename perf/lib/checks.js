// Checks shared by every scenario.
//
// A k6 check records a pass or a fail and does not stop the iteration, which
// is what a load test wants: one bad response should not end the run. The
// correctness of a response is the integration tier's job (ADR-008); these
// exist so that a run which is quietly returning 500s cannot look fast.

import { check } from "k6";

/** Record whether the response has the expected status. */
export function expectStatus(res, status) {
  return check(res, {
    [`status is ${status}`]: (r) => r.status === status,
  });
}

/** Record status and that the body parsed as JSON with the given field. */
export function expectJsonField(res, status, field) {
  return check(res, {
    [`status is ${status}`]: (r) => r.status === status,
    [`body has ${field}`]: (r) => {
      try {
        return r.json(field) !== undefined;
      } catch {
        return false;
      }
    },
  });
}
