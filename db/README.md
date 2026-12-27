# db

Postgres schema, owned by Flyway Community. See [`CLAUDE.md`](CLAUDE.md) for the
rules and [ADR-002](../decision/002-database-postgres-flyway-sqlalchemy.md) for
why.

| Path | Purpose |
|---|---|
| `migrations/V<NNN>__<what>.sql` | Versioned, immutable migrations |
| `seed/R__seed_<topic>.sql` | Local-only repeatable seed data |
| `Dockerfile` | Flyway image with the migrations baked in; runs `migrate`, giving up on a locked table after 10 seconds |
| `.sqlfluff` | SQL formatting rules, applied by `task check` |
| `.env` | Tracked template for Postgres and Flyway; copy to `.env.local` |

In `compose.yml` the `flyway` service runs once Postgres is healthy and the
backend starts after it succeeds. `task db:migrate` and `task db:info` run it by
hand; `task test` migrates a throwaway test database the same way.
