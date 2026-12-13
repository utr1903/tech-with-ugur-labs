# Each target is one step of the lecture, run in a container; nothing
# needs a local Python install. Run the steps in the order `make help`
# lists them, starting with `make up`.

# Why: step services live in the "steps" profile so a plain `up` starts
# only bob and the wire; every target below runs through this prefix.
COMPOSE := docker compose --profile steps

.DEFAULT_GOAL := help
.PHONY: help up check-up test clean

# Why: a reader who types `make` should see the steps in lecture order.
help: ## List the lecture steps in order
	@grep -E '^[[:alnum:]-]+:.*## ' $(MAKEFILE_LIST) | grep -v '^help' | awk -F':.*## ' '{printf "  %-20s %s\n", $$1, $$2}'

# Why: builds the one shared image and starts bob and the wire, which
# every later step talks to. Run it once, before anything else.
up: ## Build the lab image and start bob and the wire
	docker compose up -d --build --wait

# Why: without the image a step would die with a Docker message that
# does not say what to do; this names the step instead.
check-up:
	@docker image inspect xor-one-time-pad:local >/dev/null 2>&1 || \
		{ echo "The lab is not built: run \`make up\` first."; exit 1; }

# Why: the whole quality gate (lint, format, types, dependencies, tests)
# in a container; --build keeps the image current.
test: ## Run the quality gate
	$(COMPOSE) run --rm --build test

# Why: a clean slate between walks, so one never leaks into the next.
# --rmi all also removes both lab images, the one `make up` builds
# (xor-one-time-pad:local) and the one `make test` builds
# (xor-one-time-pad-test); an image that is already gone is skipped.
clean: ## Stop the lab; delete its volumes, output and both lab images
	docker compose --profile steps down --volumes --remove-orphans --rmi all
	find output -mindepth 1 ! -name .gitkeep -delete
