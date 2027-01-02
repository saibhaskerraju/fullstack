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
- Keep the pagination controls on screen when loading a page fails, so the user can
  go back or try again.
- Forms: react-hook-form with a zod schema (`@hookform/resolvers/zod`).
- Accessible by default: semantic elements, labelled inputs, keyboard usable,
  `role="alert"` for errors. A button repeated in each row names its row
  (`Delete: Buy milk`), and focus stays in the row when the button
  is disabled or removed.

## Logging and telemetry
Use `log` from `lib/log.ts`, never `console.*` (ESLint checks it). Never log user content.
Use `log.debug` for detail that is off by default (`LOG_LEVEL`).
Every call through `lib/api/client.ts` is logged already, with its result and time:
do not log it again in `lib/api/<resource>.ts`.
Keep `components/app-insights-provider.tsx` (root `CLAUDE.md`).

## Tests

Read `decision/008-test-tiers.md`. Three tiers, in this order of authority:

```
unit (Vitest)  <  integration (Bruno)  <  end-to-end (Playwright)
```

Where a higher tier proves a behaviour, that tier is authoritative and the lower
one may stay shallow. Do not prove the same thing twice.

### Unit tier: Vitest
- Vitest + Testing Library, next to the code: `<file>.test.ts(x)`. Mock
  `lib/api/<resource>` modules, not axios.
- `task test` fails below 80% coverage; Playwright and Bruno count towards
  neither limit. Every page and component you add gets a Vitest test.
- What it owns that no other tier can: the loading and error states of a
  component, and `describeError`. A real browser against a healthy backend
  cannot reach them without mocking, which the end-to-end tier forbids.

### End-to-end tier: Playwright
Tests in `e2e/`, run against the real stack with `task e2e`.

- **What to write**: one test per acceptance criterion, title starting with the
  id — `test("AC2: ...", ...)`; one per reachable state of each screen (success
  and empty always); and one journey per resource covering create, read, update
  and delete, with a `test.step` per user action.
- **End on the state the test is about.** A picture of the last screen of each
  passing test goes to `test-results/screens/`, where a reviewer looks at it. Delete
  the test's rows at the end only when another test needs them gone.
- **Locators**: user-facing only — `getByRole`, `getByLabel`, `getByText`. Never
  a CSS class or XPath: the DOM changes and the test breaks for no reason.
  Scope `getByRole("alert")` to `getByRole("main")`: Next.js adds its own
  `role="alert"` route announcer to every page, so an unscoped one matches two
  elements and fails strict mode.
- **Assertions**: always awaited and web-first — `await expect(locator).toBeVisible()`.
  A bare `isVisible()` does not wait a single second. Never `waitForTimeout`.
  For an input whose state comes from the server, `click()` then
  `await expect(...).toBeChecked()`; `check()` verifies the state at once and
  fails, because React puts a controlled box back until the refetch lands.
- **Data**: Playwright gives every test an isolated browser context but never an
  isolated database, and the stack keeps a persistent volume. Derive every name
  the test writes from `testInfo.parallelIndex` so parallel workers cannot
  collide, and never assert an absolute row count — `toContainText`, not "exactly
  one".
- **No mocking our own API.** `page.route()` is for genuine third parties only.
  Intercepting `/api/*` removes the only thing this tier exists for; an error
  state that needs a failing backend belongs in the unit tier.
- **Operation coverage**: every operation in `contract/openapi.json` must be
  exercised by at least one test, health probes excepted. The teardown project
  fails the run and names any operation nothing called, so a new endpoint with no
  screen behind it cannot pass.
