# ADR-003: Client-side rendering in Next.js

Date: 2026-12-05
Status: Accepted

## Context

The frontend talks to FastAPI through the Next.js `/api/*` proxy
(`proxy.ts`), and reads its telemetry settings at runtime from the `/config`
route. Both need the Next.js server. We want application data and logic to
live in the backend and pages to behave as a single-page app.

## Decision

- Keep the Next.js server (standalone output) for the proxy and `/config`.
  A static export (`output: "export"`) is not used: Next.js does not support
  `proxy.ts` or request-reading route handlers in that mode.
- **Every page is a client component** (`"use client"` on the first line).
  Data is fetched in the browser with **axios** through `/api`, managed by
  **TanStack Query**.
- No server actions, no data fetching in server components, and no new route
  handlers besides `/config`.
- `app/rendering.test.ts` enforces the first two rules.

## Consequences

- One data path: browser → `/api` proxy → FastAPI. Tracing headers survive it
  (ADR-001).
- Pages ship a static HTML shell and render data after load; there is no SEO
  benefit from server rendering, which these apps do not need.
