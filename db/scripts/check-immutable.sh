#!/usr/bin/env sh
# Fails if a versioned migration that exists on the base ref was changed or deleted.
# Applied migrations are immutable: fix mistakes with a new migration.
# Usage: db/scripts/check-immutable.sh [base-ref]   (default: origin/main)
set -eu
base="${1:-origin/main}"
if ! git rev-parse --verify --quiet "$base" >/dev/null; then
  echo "check-immutable: base ref '$base' not found; nothing to compare" >&2
  exit 0
fi
changed=$(git diff --name-only --diff-filter=MDR "$base" -- 'db/migrations/V*.sql')
if [ -n "$changed" ]; then
  echo "Versioned migrations are immutable, but these changed:" >&2
  echo "$changed" >&2
  exit 1
fi
