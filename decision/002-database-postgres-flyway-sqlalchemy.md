# ADR-002: Postgres schema owned by Flyway, accessed with async SQLAlchemy

Date: 2026-12-05
Status: Accepted

## Context

Apps built from this template store data in Postgres. Agents and people need one
unambiguous answer to "how do I change the schema?" and "how do I query it?",
or every feature invents its own.

## Decision

- **Postgres 18** runs as the `postgres` service in `compose.yml`.
- **Flyway Community (OSS)** owns the schema. Migrations are plain SQL in
  `db/migrations`, built into their own image (`db/Dockerfile`) and run by the
  `flyway` compose service once Postgres is healthy; the backend starts only
  after it completes.
- Migrations are **forward-only and immutable**. Flyway's undo needs a paid
  edition, so a mistake is fixed by a new migration. `task db:immutable` fails
  if an applied migration changes.
- The backend uses **SQLAlchemy 2 (async) with the psycopg 3 driver**. Models
  map onto the tables Flyway creates; `create_all` and Alembic are never used.
- A **schema drift test** (`backend/tests/db/test_schema_drift.py`) migrates an
  empty database and fails if the models and the real tables disagree.
- Conventions: `snake_case` plural table names, `uuid` primary keys with
  `gen_random_uuid()`, `created_at`/`updated_at timestamptz not null default
  now()` with the `set_updated_at()` trigger, every foreign key indexed, and
  integrity rules (`NOT NULL`, `CHECK`, `UNIQUE`) declared in SQL.
- Seed data is local-only: repeatable `R__seed_*.sql` scripts in `db/seed`,
  loaded only when `FLYWAY_LOCATIONS` includes that folder.

## Consequences

- The schema has one source of truth (SQL), reviewable in every pull request.
- Models are written by hand to match migrations; the drift test catches a
  mismatch in CI instead of in production.
- Rolling back means writing a new migration; destructive changes need care
  (expand, migrate data, then contract).
