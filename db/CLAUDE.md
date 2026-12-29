# db layer: Postgres + Flyway

Read `decision/002-database-postgres-flyway-sqlalchemy.md` first.

## Migrations
- One change per file in `migrations/`: `V<NNN>__<what_it_does>.sql`, three
  digits, next number after the highest existing one, e.g.
  `V002__create_users.sql`.
- Never edit or delete a versioned migration once it is on `main`
  (`task db:immutable` fails). Fix mistakes with a new migration.
- Views and functions that are replaced whole go in repeatable
  `R__<name>.sql` files (`CREATE OR REPLACE`).
- Plain SQL only; Flyway Community edition (no undo, no paid features).

## Checks
`task check` formats the SQL (SQLFluff) and refuses migrations that are unsafe
on a table in use (Squawk). Its message says what to write instead. Often:
- An index on an existing table: `CREATE INDEX CONCURRENTLY IF NOT EXISTS`,
  alone in its file. If that migration fails, drop the invalid index it leaves
  before running it again.
- A new `NOT NULL` column: add it with a default.
- A new constraint on an existing table: `NOT VALID`, then
  `VALIDATE CONSTRAINT` in the next migration.

`-- squawk-ignore <rule>` above a statement is only for a change the approved
spec asks for, such as dropping a column; say why in a comment.

## Table conventions
```sql
CREATE TABLE users (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email text NOT NULL UNIQUE,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TRIGGER users_set_updated_at BEFORE UPDATE ON users
FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```
- `snake_case`, plural table names; foreign keys `<singular>_id`
  (`user_id uuid NOT NULL REFERENCES users (id)`) with an index on each.
- Integrity rules live in the database: `NOT NULL`, `CHECK`, `UNIQUE`,
  foreign keys.
- `text` over `varchar(n)` unless the spec gives a length; `timestamptz` for
  times; `numeric` for money.

## Seed data
Local only: idempotent `R__seed_<topic>.sql` in `seed/`
(`INSERT ... ON CONFLICT DO NOTHING`). Never needed by tests.

## Commands
`task db:migrate`, `task db:info`, `task db:psql`, `task db:immutable`.
