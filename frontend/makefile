.DEFAULT_GOAL := help

.PHONY: help run build lint lint-fix format format-check typecheck test check

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*##/ {printf "  %-12s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

run: ## Start Next.js dev server
	npm run dev

build: ## Production build
	npm run build

lint: ## ESLint (fails on warnings)
	npm run lint

lint-fix: ## ESLint with autofix
	npm run lint:fix

format: ## Prettier write
	npm run format

format-check: ## Prettier check
	npm run format:check

typecheck: ## tsc --noEmit
	npm run typecheck

test: ## Vitest
	npm test

check: lint format-check typecheck ## Run all read-only checks
