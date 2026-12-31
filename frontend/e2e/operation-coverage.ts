// Which API operations the end-to-end tests actually exercised.
//
// The end-to-end tier's measure is operation coverage, not a line percentage
// (ADR-008): every operation in contract/openapi.json must be reached by at
// least one test, so an endpoint with no screen behind it cannot pass. Pure
// functions, so global.setup.ts can prove they catch a gap before any test runs.

/** One operation as the contract describes it. */
export type Operation = {
  operationId: string;
  method: string;
  path: string;
};

/** Operations whose callers are not users: the compose healthcheck calls these. */
export const EXEMPT = [/^\/api\/health(\/|$)/];

type SchemaLike = {
  paths?: Record<string, Record<string, { operationId?: string }>>;
};

/** Every operation in an OpenAPI document, in a stable order. */
export const operationsFromSchema = (schema: SchemaLike): Operation[] =>
  Object.entries(schema.paths ?? [])
    .flatMap(([path, methods]) =>
      Object.entries(methods).map(([method, operation]) => ({
        operationId: operation.operationId ?? `${method} ${path}`,
        method: method.toUpperCase(),
        path,
      })),
    )
    .sort((a, b) => a.operationId.localeCompare(b.operationId));

/** True when an operation's callers are not users. */
export const isExempt = (operation: Operation): boolean =>
  EXEMPT.some((pattern) => pattern.test(operation.path));

/** A contract path, with {placeholders}, as a regular expression. */
const pathPattern = (path: string): RegExp =>
  new RegExp(
    `^${path
      .split("/")
      .map((segment) =>
        segment.startsWith("{") && segment.endsWith("}")
          ? "[^/]+"
          : segment.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"),
      )
      .join("/")}$`,
  );

/** The operation a recorded `METHOD /path` call belongs to, if any. */
export const matchCall = (
  call: string,
  operations: Operation[],
): Operation | undefined => {
  const [method, path] = call.split(" ");
  return operations.find(
    (operation) =>
      operation.method === method && pathPattern(operation.path).test(path),
  );
};

/**
 * Operation ids the calls never reached, exempt ones aside.
 *
 * An empty list is the only passing result.
 */
export const missingOperations = (
  schema: SchemaLike,
  calls: string[],
): string[] => {
  const operations = operationsFromSchema(schema);
  const reached = new Set(
    calls
      .map((call) => matchCall(call, operations)?.operationId)
      .filter((id): id is string => id !== undefined),
  );
  return operations
    .filter(
      (operation) =>
        !isExempt(operation) && !reached.has(operation.operationId),
    )
    .map((operation) => operation.operationId);
};
