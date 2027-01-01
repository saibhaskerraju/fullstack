// Runs after every browser test: the end-to-end tier's gate.
//
// Fails the run when an operation in contract/openapi.json was reached by no
// test, naming each one. Health probes are exempt; writes are not (ADR-008).
import fs from "node:fs";
import path from "node:path";

import { expect, test as teardown } from "@playwright/test";

import { CALLS_DIR } from "./fixtures";
import { missingOperations } from "./operation-coverage";

const CONTRACT = path.resolve(__dirname, "../../contract/openapi.json");

/** Every call the workers recorded, merged. */
const recordedCalls = (): string[] => {
  if (!fs.existsSync(CALLS_DIR)) return [];
  const calls = fs
    .readdirSync(CALLS_DIR)
    .filter((name) => name.endsWith(".json"))
    .flatMap(
      (name) =>
        JSON.parse(
          fs.readFileSync(path.join(CALLS_DIR, name), "utf8"),
        ) as string[],
    );
  return [...new Set(calls)].sort();
};

teardown("every API operation is exercised by a test", async () => {
  const schema = JSON.parse(fs.readFileSync(CONTRACT, "utf8")) as {
    paths?: Record<string, Record<string, { operationId?: string }>>;
  };
  const missing = missingOperations(schema, recordedCalls());

  expect(
    missing,
    `No end-to-end test reaches these operations: ${missing.join(", ")}. ` +
      "Add a test that drives the screen behind each one, or remove the endpoint " +
      "(ADR-008). Health probes are exempt already.",
  ).toEqual([]);
});
