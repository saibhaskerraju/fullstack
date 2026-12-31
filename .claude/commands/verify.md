---
description: Run every gate in tier order and report exactly what passed and what failed
allowed-tools: Bash, Read, Grep, Glob, Edit, Write
---

Run this repo's definition of done. The gates are ordered cheapest-first, so a
failure costs the least time to find: a type error should not wait behind a
Docker build.

Run each of these in order, each as its own Bash call, and **stop at the first
failure**:

- `task check` — pre-commit: lint, format, types, security, secrets, Dockerfiles
- `task test` — the unit tier, over 80% coverage, against a Flyway-migrated test database
<!-- >>> layer:api -->
- `task contract` — the OpenAPI contract and the types generated from it are current
- `task bruno` — the integration tier, on its own throwaway stack
<!-- <<< layer:api -->
<!-- >>> layer:web -->
- `task e2e` — Playwright against the running stack, including the operation-coverage gate
<!-- <<< layer:web -->

Each of these takes minutes. Run them with `run_in_background: true` and wait
for the completion notification rather than polling the output file.

$ARGUMENTS narrows the run: given one or more gate names, run only those, still
in the order above. Given nothing, run all of them.

## Rules while fixing what fails

These come from the root `CLAUDE.md` and
`decision/006-standards-checked-by-code.md`, and they are not negotiable:

- Never weaken a test, skip one, or delete one to get green. Fix the cause.
- Never add `# noqa`, `# type: ignore`, `eslint-disable` or `@ts-ignore`.
- Never lower a coverage threshold or a function-size limit, and never change
  anything in `codeql/`.
- If a gate seems to need something the standards do not allow, stop and ask
  rather than improvising.

<!-- >>> layer:web -->
## Known local snag

`task e2e` reads `backend/.env.local`, and `task env:local` never overwrites an
existing one. An `.env.local` written before this app had a database has no
`DATABASE_URL`, and the stack then fails to start with `DATABASE_URL is not set`.
Never read or print that file. If `task e2e` fails that way, say so and ask the
owner to add a `DATABASE_URL` line matching `backend/.env`.

<!-- <<< layer:web -->
## Report

One line per gate: its name, pass or fail, and the numbers it printed — tests
passed, coverage percentage, assertion counts. Name any gate you did not run and
why. Report failures with the output that shows them; never summarise a failure
as a pass.
