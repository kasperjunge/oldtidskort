.DEFAULT_GOAL := help
.PHONY: help setup data data-refresh site-data dev site preview lint format typecheck test e2e check

UV  ?= uv
NPM ?= npm --prefix web

help: ## List the available targets
	@echo "Usage: make <target>"
	@echo
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z0-9_-]+:.*## / {printf "  %-13s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Install Python and web dependencies and the pre-commit hooks
	$(UV) sync --extra dev
	$(NPM) ci
	uvx pre-commit install || echo 'warning: pre-commit hooks were not installed; run "uvx pre-commit install" inside the git checkout.' >&2

data: ## Build every map layer and the combined dataset (uses the download cache)
	$(UV) run oldtidskort build all

data-refresh: ## Like 'data', but download all source data again
	$(UV) run oldtidskort build all --refresh

site-data: ## Write the compact map data to web/public/data/lokaliteter.json
	$(UV) run oldtidskort site data

dev: ## Write the map data and start the Vite dev server
	@$(UV) run oldtidskort site data || { \
		echo; \
		echo "Could not write the map data. Run 'make data' first to build data/processed/."; \
		exit 1; \
	}
	$(NPM) run dev

site: site-data ## Build the static site into web/dist and validate it
	$(NPM) run build
	$(UV) run oldtidskort site validate web/dist

preview: ## Serve the built site from web/dist
	$(NPM) run preview

lint: ## Lint and format-check Python and web code
	$(UV) run ruff check .
	$(UV) run ruff format --check .
	$(NPM) run check
	$(NPM) run format:check

format: ## Format Python and web code and apply safe lint fixes
	$(UV) run ruff format .
	$(UV) run ruff check --fix .
	$(NPM) run format

typecheck: ## Type-check the Python package with mypy
	$(UV) run mypy src

test: ## Run the Python and web unit tests
	$(UV) run pytest
	$(NPM) run test

e2e: ## Run the Playwright smoke tests against a production build
	$(NPM) run e2e

check: lint typecheck test ## Run lint, typecheck and tests (run before finishing)
