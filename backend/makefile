.DEFAULT_GOAL := help

# `make run` sources .env.local in the shell (not via Make `include`) so quoted values parse correctly.
ENV_FILE ?= .env.local

.PHONY: help run lint format typecheck security audit test openapi check

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*##/ {printf "  %-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

run: ## Start FastAPI with hot reload (env from .env.local; HOST/PORT default 0.0.0.0:8000)
	@set -a; [ -f "$(ENV_FILE)" ] && . "./$(ENV_FILE)"; set +a; \
	exec uvicorn app.main:app --reload --host "$${HOST:-0.0.0.0}" --port "$${PORT:-8000}"

lint: ## Ruff check (read-only)
	ruff check --no-fix .

format: ## Ruff autofix + format (rewrites files)
	ruff check --fix .
	ruff format .

typecheck: ## ty
	ty check

security: ## bandit
	bandit -q -c pyproject.toml -r .

audit: ## pip-audit of the runtime dependencies (needs network)
	uv export --no-dev --format requirements-txt --quiet | pip-audit --disable-pip --requirement /dev/stdin

test: ## pytest (needs DATABASE_URL pointing at a Flyway-migrated database)
	pytest

openapi: ## Write contract/openapi.json from the app
	python scripts/export_openapi.py

check: lint typecheck security ## Run all read-only checks
	ruff format --check .

.PHONY: activate
activate:
	@if [ -f ".venv/bin/activate" ]; then \
		printf 'source .venv/bin/activate\n'; \
	elif [ -f "venv/bin/activate" ]; then \
		printf 'source venv/bin/activate\n'; \
	else \
		echo "No virtualenv found (.venv or venv). Create one with: python3 -m venv .venv"; exit 1; \
	fi
