# frontend

Next.js 16 (App Router) frontend, TypeScript only. Node 22 lives inside Docker — nothing needs to be installed on the host.

## Layout

See [`CLAUDE.md`](CLAUDE.md) for the rules. Every page is a client component (ADR-003).

| Path                                   | Purpose                                                                                       |
| -------------------------------------- | --------------------------------------------------------------------------------------------- |
| `app/page.tsx`, `app/layout.tsx`       | Page and shell; `Providers` wraps the body                                                    |
| `app/config/route.ts`                  | `GET /config`: App Insights connection string and OTel identity from env at runtime           |
| `app/rendering.test.ts`                | Enforces client-side rendering (no server actions, `"use client"` pages)                      |
| `components/providers.tsx`             | `AppInsightsProvider` + TanStack Query client                                                 |
| `components/app-insights-provider.tsx` | Browser SDK init, telemetry initializer, log sink                                             |
| `components/ui/`                       | shadcn/ui components (`components.json`)                                                      |
| `components/health-status.tsx`         | Example of a query with loading / error / success states                                      |
| `lib/api/client.ts`                    | Axios instance (`baseURL: /api`) and `Schemas` types                                          |
| `lib/api/schema.d.ts`                  | Generated from `../contract/openapi.json` (`npm run api:types`); never edit                   |
| `lib/api/<resource>.ts`                | Typed API functions per resource                                                              |
| `lib/api/problem.ts`                   | `describeError`: problem details → user message                                               |
| `lib/log.ts`                           | Console + App Insights `trackTrace` logger with startup buffering                             |
| `lib/utils.ts`                         | `cn()` class-name helper                                                                      |
| `e2e/`                                 | Playwright tests, run by `task e2e` against the stack                                         |
| `proxy.ts`                             | Rewrites `/api/*` to `BACKEND_BASEURL`; forwards headers so `traceparent` reaches the backend |
| `.env`                                 | Tracked template; copy to `.env.local` (gitignored)                                           |

## Run

From the project root, together with the backend:

```sh
task up
```

Then open http://localhost:3000.

## Dev container

Open the repo in VS Code → "Dev Containers: Reopen in Container" → **fullstack-frontend**. It uses the `dev` stage of `frontend/Dockerfile` via `compose-container.yml`. Dependencies are baked into the image at `/app/node_modules` (symlinked to `/node_modules`, so they resolve from the mounted workspace). Port 3000 is forwarded to the host.

All commands below run inside the dev container from `/workspace/frontend`.

## Commands

Every `make` target wraps an npm script, so `make lint` and `npm run lint` are interchangeable. Run `make` (or `make help`) to list targets.

| make           | npm script             | What it does                                    | Why                                                                                                             |
| -------------- | ---------------------- | ----------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `run`          | `npm run dev`          | `next dev` on port 3000 with hot reload         | Day-to-day development.                                                                                         |
| `build`        | `npm run build`        | `next build` (production, `output: standalone`) | Same build the runtime Docker stage performs; run it to catch build-only errors before pushing.                 |
| `lint`         | `npm run lint`         | `eslint . --max-warnings 0`                     | Code-quality rules (Next.js core-web-vitals + typescript-eslint). Warnings fail the run so nothing accumulates. |
| `lint-fix`     | `npm run lint:fix`     | `eslint . --fix`                                | Applies the auto-fixable subset of `lint`.                                                                      |
| `format`       | `npm run format`       | `prettier --write .`                            | Rewrites files to the project style (`.prettierrc`).                                                            |
| `format-check` | `npm run format:check` | `prettier --check .`                            | Read-only version of `format`; this is what CI/pre-commit style gates should run.                               |
| `typecheck`    | `npm run typecheck`    | `next typegen && tsc --noEmit`                  | Full TypeScript type-check. `next dev` only type-checks files it compiles, so this catches the rest.            |
| `test`         | `npm test`             | `vitest run`                                    | Unit and component tests.                                                                                       |
| `check`        | —                      | `lint` → `format-check` → `typecheck`           | One read-only gate to run before committing; stops at the first failure.                                        |

`npm run e2e` runs Playwright (normally via `task e2e`), and `npm run api:types` regenerates `lib/api/schema.d.ts`. `start` (`npm run start`) exists for completeness but is only meaningful after `build`; the Docker runtime image uses the standalone server directly.

### Ignored paths

ESLint, Prettier and `tsc` all skip `node_modules`, `.next`, `out`, `build`, `coverage` and `next-env.d.ts` (ESLint `globalIgnores`, `.prettierignore` + `.gitignore`, `tsconfig.json` `exclude`). `package-lock.json`, `AGENTS.md` and `CLAUDE.md` are additionally excluded from Prettier.

## Conventions

- **TypeScript only.** `tsconfig.json` has `allowJs: false` and ESLint reports any `.js/.jsx/.cjs/.mjs` source file as an error. Only `*.config.mjs` (ESLint, PostCSS) is exempt because those tools require JS config files.
- **Formatting is Prettier's job, not ESLint's.** `eslint-config-prettier` is the last entry in `eslint.config.mjs` so the two tools never disagree.
- **Backend calls go through the proxy.** Browser code calls same-origin `/api/...`; `proxy.ts` rewrites `/api/*` to `${BACKEND_BASEURL}/api/*` on the server. Never put the backend host in client code. The shared axios instance in `lib/api/client.ts` already has `baseURL: "/api"`.

## Environment variables

Read by the Next.js server at runtime (not at build) and, for the telemetry
ones, served to the browser via `/config`.

| Variable                                | Used by                 | Value                                                                                                                                |
| --------------------------------------- | ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `BACKEND_BASEURL`                       | `proxy.ts`              | Backend URL as seen from the Next.js server, e.g. `http://fastapi:8000` inside compose. Required; the proxy throws if it is missing. |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | `/config` → browser SDK | Empty disables browser telemetry (with a `[Frontend]` warning)                                                                       |
| `ENV_MODE`                              | `/config` → browser SDK | → `customDimensions["deployment.environment"]`                                                                                       |
| `LOG_LEVEL`                             | `/config` → browser SDK | Least serious log line to write and send: `DEBUG`, `INFO`, `WARNING` or `ERROR`. Empty or unknown means `INFO`                       |
| `OTEL_SERVICE_NAMESPACE`                | `/config` → browser SDK | With `OTEL_SERVICE_NAME` → `cloud_RoleName`                                                                                          |
| `OTEL_SERVICE_NAME`                     | `/config` → browser SDK | `frontend`                                                                                                                           |
| `OTEL_SERVICE_INSTANCE_ID`              | `/config` → browser SDK | → `cloud_RoleInstance`                                                                                                               |

Read from `frontend/.env.local` by compose. There are no `NEXT_PUBLIC_*` variables; the browser never needs the backend address.

## Telemetry

`AppInsightsProvider` fetches `/config`, initialises the SDK with CORS
correlation and request-header tracking so every `fetch` to `/api/*` carries a
`traceparent`, stamps the role/instance/environment on each envelope, and
registers `lib/log.ts` as a sink so `[Frontend]` lines land in the `traces`
table. `lib/log.ts` is the only logging entry point — never use `console.*`
directly. Log lines carry lengths and timings, never user content. Details in
[ADR-001](../decision/001-distributed-tracing-app-insights.md).

Browser ad/privacy blockers often block the ingestion endpoint; use a clean
profile when verifying.

## Dependencies

Add or remove packages from a terminal inside the dev container:

```sh
npm install <pkg>
npm install --save-dev <pkg>
npm uninstall <pkg>
```

This updates `package.json`/`package-lock.json` in the mounted workspace. Rebuild the image afterwards (`docker compose -f compose-container.yml build frontend`, then "Dev Containers: Rebuild Container") so `/app/node_modules` matches the lockfile; the pre-commit `build-tool-images` hook does the image rebuild automatically when either file changes.
