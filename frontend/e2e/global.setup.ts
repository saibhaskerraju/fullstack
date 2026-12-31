// Runs once before the browser tests, and proves two things.
//
// 1. The operation-coverage rule works, on fabricated input. An empty result in
//    the teardown then means the tests really did reach every operation, not
//    that the checker is broken — the same reason
//    backend/tests/test_architecture.py self-tests its own rules.
// 2. Nothing is left over from an earlier run.
import fs from "node:fs";

import { expect, test as setup } from "@playwright/test";

import { CALLS_DIR } from "./fixtures";
import {
  isExempt,
  matchCall,
  missingOperations,
  operationsFromSchema,
} from "./operation-coverage";

const SCHEMA = {
  paths: {
    "/api/health": { get: { operationId: "get_health" } },
    "/api/v1/todos": {
      get: { operationId: "list_todos" },
      post: { operationId: "create_todo" },
    },
    "/api/v1/todos/{todo_id}": {
      get: { operationId: "get_todo" },
      delete: { operationId: "delete_todo" },
    },
  },
};

setup("the operation-coverage rule finds a gap", async () => {
  expect(operationsFromSchema(SCHEMA).map((o) => o.operationId)).toEqual([
    "create_todo",
    "delete_todo",
    "get_health",
    "get_todo",
    "list_todos",
  ]);

  // A placeholder segment matches any one id, and only the right method.
  const operations = operationsFromSchema(SCHEMA);
  expect(matchCall("GET /api/v1/todos/abc-123", operations)?.operationId).toBe(
    "get_todo",
  );
  expect(
    matchCall("DELETE /api/v1/todos/abc-123", operations)?.operationId,
  ).toBe("delete_todo");
  expect(matchCall("PATCH /api/v1/todos/abc-123", operations)).toBeUndefined();
  expect(
    matchCall("GET /api/v1/todos/abc-123/extra", operations),
  ).toBeUndefined();

  // Health probes are exempt; everything else must be reached.
  expect(operations.filter(isExempt).map((o) => o.operationId)).toEqual([
    "get_health",
  ]);
  expect(missingOperations(SCHEMA, [])).toEqual([
    "create_todo",
    "delete_todo",
    "get_todo",
    "list_todos",
  ]);
  expect(
    missingOperations(SCHEMA, [
      "POST /api/v1/todos",
      "GET /api/v1/todos",
      "GET /api/v1/todos/abc-123",
    ]),
  ).toEqual(["delete_todo"]);
  expect(
    missingOperations(SCHEMA, [
      "POST /api/v1/todos",
      "GET /api/v1/todos",
      "GET /api/v1/todos/abc-123",
      "DELETE /api/v1/todos/abc-123",
    ]),
  ).toEqual([]);
});

setup("no recorded calls are left from an earlier run", async () => {
  fs.rmSync(CALLS_DIR, { recursive: true, force: true });
  expect(fs.existsSync(CALLS_DIR)).toBe(false);
});
