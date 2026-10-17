# frontend

Next.js 16 (App Router) frontend, TypeScript only. Node 22 lives inside Docker — nothing needs to be installed on the host.

## Run

From the project root, together with the backend:

```sh
docker compose up --build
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
| `typecheck`    | `npm run typecheck`    | `tsc --noEmit`                                  | Full TypeScript type-check. `next dev` only type-checks files it compiles, so this catches the rest.            |
| `check`        | —                      | `lint` → `format-check` → `typecheck`           | One read-only gate to run before committing; stops at the first failure.                                        |

`start` (`npm run start`) exists for completeness but is only meaningful after `build`; the Docker runtime image uses the standalone server directly.

### Ignored paths

ESLint, Prettier and `tsc` all skip `node_modules`, `.next`, `out`, `build`, `coverage` and `next-env.d.ts` (ESLint `globalIgnores`, `.prettierignore` + `.gitignore`, `tsconfig.json` `exclude`). `package-lock.json`, `AGENTS.md` and `CLAUDE.md` are additionally excluded from Prettier.

## Conventions

- **TypeScript only.** `tsconfig.json` has `allowJs: false` and ESLint reports any `.js/.jsx/.cjs/.mjs` source file as an error. Only `*.config.mjs` (ESLint, PostCSS) is exempt because those tools require JS config files.
- **Formatting is Prettier's job, not ESLint's.** `eslint-config-prettier` is the last entry in `eslint.config.mjs` so the two tools never disagree.
- **Backend calls go through the proxy.** Browser code calls same-origin `/api/...`; `proxy.ts` rewrites `/api/*` to `${BACKEND_BASEURL}/api/*` on the server. Never put the backend host in client code. The shared axios instance in `lib/api.ts` already has `baseURL: "/api"`.

## Environment variables

| Variable          | Used by    | Value                                                                                                                                |
| ----------------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `BACKEND_BASEURL` | `proxy.ts` | Backend URL as seen from the Next.js server, e.g. `http://fastapi:8000` inside compose. Required; the proxy throws if it is missing. |

Read from `frontend/.env.local` by compose. There are no `NEXT_PUBLIC_*` variables; the browser never needs the backend address.

## Dependencies

Add or remove packages from a terminal inside the dev container:

```sh
npm install <pkg>
npm install --save-dev <pkg>
npm uninstall <pkg>
```

This updates `package.json`/`package-lock.json` in the mounted workspace. Rebuild the image afterwards (`docker compose -f compose-container.yml build frontend`, then "Dev Containers: Rebuild Container") so `/app/node_modules` matches the lockfile; the pre-commit `build-tool-images` hook does the image rebuild automatically when either file changes.
