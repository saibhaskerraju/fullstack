# Seed data (local only)

Repeatable Flyway scripts named `R__seed_<topic>.sql`, loaded only when
`FLYWAY_LOCATIONS` includes `filesystem:/flyway/seed` (see `db/.env`).
They run after all versioned migrations and again whenever they change, so
write them idempotently: `INSERT ... ON CONFLICT DO NOTHING`.
