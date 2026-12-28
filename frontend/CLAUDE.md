# web layer: Next.js

Read `decision/003-client-side-rendering.md` and
`decision/001-distributed-tracing-app-insights.md`.

## Rendering
- Every `page.tsx` starts with `"use client";`. No server actions, no data
  fetching in server components, no new route handlers (only `/config`).
  `app/rendering.test.ts` enforces this.

## Data
- The browser calls only same-origin `/api/*` (proxied by `proxy.ts`), with
  the axios instance in `lib/api/client.ts`.
- One module per resource in `lib/api/<resource>.ts` exporting typed functions;
  request/response types come from `Schemas[...]` (generated from
  `contract/openapi.json` into `lib/api/schema.d.ts`; never edit that file).
- Components read and write server data with TanStack Query (`useQuery`,
  `useMutation`, invalidate the resource's query key after a write).
- Show errors with `describeError` from `lib/api/problem.ts`.

## UI
- Tailwind CSS v4 and shadcn/ui components in `components/ui` (add more with
  `npx shadcn@latest add <component>`). No other component library, and no
  home-made buttons, inputs, tables, dialogs or side panels (`task codeql` checks it).
- Functions and components stay under 10 branches and 80 lines (ESLint): split
  a long component.
- Every screen handles loading, empty, error and success states.
- Forms: react-hook-form with a zod schema (`@hookform/resolvers/zod`).
- Accessible by default: semantic elements, labelled inputs, keyboard usable,
  `role="alert"` for errors.

## Logging and telemetry
Use `log` from `lib/log.ts`, never `console.*` (ESLint checks it). Never log user content.
Use `log.debug` for detail that is off by default (`LOG_LEVEL`).
Every call through `lib/api/client.ts` is logged already, with its result and time:
do not log it again in `lib/api/<resource>.ts`.
Keep `components/app-insights-provider.tsx` (root `CLAUDE.md`).

## Tests
- Vitest + Testing Library, next to the code: `<file>.test.ts(x)`. Mock
  `lib/api/<resource>` modules, not axios.
- `task test` fails below 80% coverage; Playwright tests do not count. Every
  page and component you add gets a Vitest test.
- Playwright end-to-end tests in `e2e/`, at least one per acceptance
  criterion, title starting with the id: `test("AC2: ...", ...)`. They run
  against the real stack with `task e2e`.
