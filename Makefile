LANGUAGE ?= en
export LANGUAGE
export TRACE_ID
DC = docker compose --progress quiet
.PHONY: demo test down build legacy

build:
	@$(DC) build

demo: build
	@$(DC) run --rm lab python demo.py

legacy:
	@set -e; COMPOSE_PROJECT_NAME=legacy-$$(openssl rand -hex 6); \
	OIDC_SECRET=$$(openssl rand -hex 24); raw=$$(openssl rand -base64 32); \
	COOKIE_SECRET=$$(printf '%s' "$$raw" | tr '/+' '_-'); \
	ENROLL_PASS=$$(openssl rand -hex 20); \
	export COMPOSE_PROJECT_NAME OIDC_SECRET COOKIE_SECRET ENROLL_PASS; \
	compose='$(DC) -f compose.legacy.yaml'; \
	trap '$$compose down --volumes' EXIT; \
	$$compose run --build --rm lab python legacy.py

test: build
	@$(DC) run --rm lab sh -ec 'ruff check . && ruff format --check . && ty check . && pytest -q'

down:
	@$(DC) down --volumes
