# Security

## Reporting

Report vulnerabilities privately through GitHub's
[security advisories](https://github.com/saibhaskerraju/fullstack/security/advisories/new)
rather than a public issue. Include reproduction steps and the affected
component (backend, frontend, compose, Azure MCP).

## What the template does

- **No secrets in images.** Connection strings and credentials are read from
  `.env.local` at container start; the frontend receives its telemetry
  configuration at runtime from `/config`. `.env.local` and `azure-mcp/.env.local`
  are gitignored; `gitleaks` runs on every commit.
- **Static scanning in pre-commit:** bandit (Python), semgrep `p/typescript`
  (frontend), hadolint (Dockerfiles), `npm audit --audit-level=high`.
- **Container hardening:** pinned base images, multi-stage builds, the
  frontend runtime runs as the non-root `node` user, Next.js standalone output
  only.
- **Same-origin API.** The browser never calls the backend directly; `/api/*`
  is proxied by Next.js, so the backend port does not need to be exposed to
  browsers in a real deployment.
- **Telemetry hygiene.** Logs and spans carry lengths, counts and timings —
  never user content. See ADR-001.
- **Azure MCP is read-only and loopback-only.** `--read-only`, published on
  `127.0.0.1` only, service principal with reader-class roles. Incoming MCP
  authentication is disabled, so anyone with access to the host's port 8080
  acts as that principal — do not expose it beyond localhost or grant the
  principal write roles.

## Known gaps

- There is no authentication or rate limiting on the backend API; the template
  assumes you add these before exposing it.
- Dependencies are not auto-updated; run `npm audit` / `uv lock --upgrade`
  periodically.
