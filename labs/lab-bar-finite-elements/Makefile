# Each target is one step of the lecture, run in a container; nothing
# needs a local Python install. Run the steps in the order `make help`
# lists them, starting with `make up`.

# Why: step services live in the "steps" profile so a plain `up` starts
# nothing; every target below runs through this prefix.
COMPOSE := docker compose --profile steps

.DEFAULT_GOAL := help
.PHONY: help up check-up derive solve converge check figures e2e test clean empty-output

# Why: a reader who types `make` should see the steps in lecture order.
help: ## List the lecture steps in order
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | grep -v '^help' | awk -F':.*## ' '{printf "  %-20s %s\n", $$1, $$2}'

# Why: builds the one image every step runs in, then shows the tour: every
# case on 4 linear and on 2 quadratic elements, beside the key and its
# checks. Run it once, first.
up: ## Build the lab image and take the tour
	$(COMPOSE) build lab
	$(COMPOSE) run --rm lab app tour

# Why: without the image a step would die with a Docker message that
# does not say what to do; this names the step instead.
check-up:
	@docker image inspect bar-fe:local >/dev/null 2>&1 || \
		{ echo "The lab is not built: run \`make up\` first."; exit 1; }

# Why: one derivation printed step by step, as text or (FORMAT=latex) as
# `$$` blocks. TOPIC and FORMAT are passed only when set, so the program's
# own defaults apply; with no TOPIC the program lists the topic names.
derive: check-up ## Print one derivation: make derive [TOPIC=<name>] [FORMAT=latex]
	$(COMPOSE) run --rm lab app derive $(TOPIC) $(if $(FORMAT),--format $(FORMAT))

# Why: one case solved and printed step by step. ELEMENTS and ORDER are
# passed only when set, so the program's own defaults (4 elements, linear)
# apply otherwise; with no CASE the program lists the case names.
solve: check-up ## Solve one case: make solve CASE=<name> [ELEMENTS=<n>] [ORDER=<1|2>]
	$(COMPOSE) run --rm lab app solve $(CASE) $(if $(ELEMENTS),--elements $(ELEMENTS)) $(if $(ORDER),--order $(ORDER))

# Why: the convergence study, every case at both degrees on meshes of
# 1 to 64 elements, with the measured slopes beside the theory.
converge: check-up ## Measure how the error falls as the mesh is refined
	$(COMPOSE) run --rm lab app converge

# Why: all six checks on every case and degree, one line each with the
# value and its limit; the exit code is 1 when any line does not hold.
check: check-up ## Run every check
	$(COMPOSE) run --rm lab app check

# Why: the lecture's figures (weak form, shape functions, reference element,
# Gauss rules, assembly, one per case against its exact solution, and the
# measured convergence), drawn by the lab's own code; they land in ./output
# and come out the same on every run.
figures: check-up ## Draw the lecture's figures
	$(COMPOSE) run --rm lab app figures

# Why: one command that walks the whole lecture from a clean build and
# verifies it: the quality gate, the tour, every derivation, every solve,
# every check, the convergence study and every figure.
# Pass E2E_KEEP=1 to keep the images and output afterwards.
e2e: ## Run every step from a clean build and verify it (several minutes)
	./scripts/e2e.sh

# Why: the whole quality gate (lint, format, types, dependencies, tests)
# in a container; --build keeps the image current.
test: ## Run the quality gate
	$(COMPOSE) run --rm --build test

# Why: a clean slate between walks, so one never leaks into the next.
# output/ is emptied first, while the image that can empty it still
# exists; --rmi all then removes both lab images, the one `make up`
# builds and the one `make test` builds; an image already gone is skipped.
clean: ## Stop the lab; delete its output and both lab images
	@$(MAKE) --no-print-directory empty-output
	$(COMPOSE) down --volumes --remove-orphans --rmi all

# Why: the container runs as root, so on a Linux engine the files it
# writes to output/ belong to root and the host cannot delete them. While
# the image exists the container empties the folder itself; the host's
# own pass then removes whatever is left (all of it when there is no
# image) and, if even that fails, says what to remove by hand. The
# second `find` looks at what is left, because the BSD `find` of macOS
# exits 0 even when a -delete fails.
empty-output:
	@if docker image inspect bar-fe:local >/dev/null 2>&1; then \
		$(COMPOSE) run --rm -T lab find /app/output -mindepth 1 ! -name .gitkeep -delete </dev/null || true; \
	fi
	@find output -mindepth 1 ! -name .gitkeep -delete 2>/dev/null; \
	if [ -n "$$(find output -mindepth 1 ! -name .gitkeep)" ]; then \
		echo "output/ holds files this user cannot delete (written as root by the container); remove them with: sudo find output -mindepth 1 ! -name .gitkeep -delete ; then run make clean again"; \
		exit 1; \
	fi
