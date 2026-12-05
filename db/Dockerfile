# syntax=docker/dockerfile:1

# Flyway Community (OSS) edition: forward-only migrations, no undo.
FROM flyway/flyway:13.13.0-alpine

COPY migrations /flyway/sql
COPY seed /flyway/seed

# Seed data is opt-in: add filesystem:/flyway/seed to FLYWAY_LOCATIONS locally,
# never in production.
ENV FLYWAY_LOCATIONS=filesystem:/flyway/sql \
    FLYWAY_CONNECT_RETRIES=60 \
    FLYWAY_VALIDATE_MIGRATION_NAMING=true

CMD ["migrate"]
