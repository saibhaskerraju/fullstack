# ADR-005: HTTP API conventions

Date: 2026-12-05
Status: Accepted

## Context

Consistent APIs let the frontend, tests and agents rely on the same shapes
everywhere.

## Decision

- Resources live under **`/api/v1/`**; only the health probes sit outside it
  (`/api/health`, `/api/health/db`).
- JSON fields are **`snake_case`**, matching Python and Postgres.
- Every error is **RFC 9457 problem details** (`application/problem+json`,
  `type`, `title`, `status`, `detail`, plus `errors` for validation), rendered
  by `app/errors.py`. Services raise `NotFoundError`, `ConflictError` or another
  `AppError` subclass; handlers never build error responses by hand.
- List endpoints accept `limit` (1–100, default 20) and `offset`, and return
  `Page[T]`: `items`, `total`, `limit`, `offset`.
- The OpenAPI `operationId` of each route is its handler's function name, so
  names must be unique; generated client types use them.
- No authentication for now. Apps built from the template must not be exposed
  publicly until an auth decision is recorded.
- Outbound HTTP calls from the backend use **httpx**.

## Consequences

- `backend/tests/test_api_contract.py` fails on routes outside `/api/v1/` and on
  duplicate operation ids.
- The frontend's `describeError` turns any problem body into a user message.
