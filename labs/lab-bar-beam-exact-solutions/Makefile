# Each target is one step of the lecture, run in a container; nothing
# needs a local Python install. Run the steps in the order `make help`
# lists them, starting with `make up`.

# Why: step services live in the "steps" profile so a plain `up` starts
# nothing; every target below runs through this prefix.
COMPOSE := docker compose --profile steps

.DEFAULT_GOAL := help
.PHONY: help up check-up cases derive check compare figures key e2e test clean empty-output

# Why: a reader who types `make` should see the steps in lecture order.
help: ## List the lecture steps in order
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | grep -v '^help' | awk -F':.*## ' '{printf "  %-20s %s\n", $$1, $$2}'

# Why: builds the one image every step runs in, then shows every solution
# at a glance so the first run already ends in results. Run it once, first.
up: ## Build the lab image and take the tour of every solution
	$(COMPOSE) build lab
	$(COMPOSE) run --rm lab app tour

# Why: without the image a step would die with a Docker message that
# does not say what to do; this names the step instead.
check-up:
	@docker image inspect bar-beam-exact:local >/dev/null 2>&1 || \
		{ echo "The lab is not built: run \`make up\` first."; exit 1; }

# Why: the list of load cases the lecture solves.
cases: check-up ## List the load cases
	$(COMPOSE) run --rm lab app cases

# Why: one case, solved and printed step by step as you would write it
# by hand. THEORY is passed only when set, so a bar keeps its own theory
# and a beam defaults to euler-bernoulli; FORMAT=latex prints $$ blocks.
derive: check-up ## Print one derivation: make derive CASE=<name> [THEORY=...] [FORMAT=latex]
	@test -n "$(CASE)" || { echo "Name a case: make derive CASE=beam-cantilever-tip-force (see make cases)"; exit 1; }
	$(COMPOSE) run --rm lab app derive $(CASE) $(if $(THEORY),--theory $(THEORY)) $(if $(FORMAT),--format $(FORMAT))

# Why: the independent checks of every solution (residuals, handbook,
# statics, the stiff-shear limit, SciPy's solver, SymPy's Beam), counted.
check: check-up ## Run every check on every solution
	$(COMPOSE) run --rm lab app check

# Why: shows when shear deformation matters (the Timoshenko-to-Euler-Bernoulli
# ratio over the slenderness L/h) and which forces the theories share.
compare: check-up ## Compare the two beam theories over the slenderness
	$(COMPOSE) run --rm lab app compare

# Why: the README's figures (the cut-out slices, the two kinematics, every
# load case with its internal forces and deformed shape, and the two
# theories side by side), drawn from the exact solutions, never by hand;
# they land in ./output and come out the same on every run.
figures: check-up ## Draw the README's figures from the exact solutions
	$(COMPOSE) run --rm lab app figures

# Why: the exact solutions as a plain-Python package (standard library
# only) that later lectures import to check numerical methods; it lands in
# output/answer_key, and the copy committed as src/answer_key is the same.
key: check-up ## Write the exact solutions as plain Python functions
	$(COMPOSE) run --rm lab app key

# Why: one command that proves the whole lab from a clean build: the
# gate, every check, every derivation, every figure and the answer key.
# Pass E2E_KEEP=1 to keep the images and output afterwards.
e2e: ## Run every step from a clean build and verify it (a few minutes; longer on the first build)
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
	@if docker image inspect bar-beam-exact:local >/dev/null 2>&1; then \
		$(COMPOSE) run --rm -T lab find /app/output -mindepth 1 ! -name .gitkeep -delete </dev/null || true; \
	fi
	@find output -mindepth 1 ! -name .gitkeep -delete 2>/dev/null; \
	if [ -n "$$(find output -mindepth 1 ! -name .gitkeep)" ]; then \
		echo "output/ holds files this user cannot delete (written as root by the container); remove them with: sudo find output -mindepth 1 ! -name .gitkeep -delete ; then run make clean again"; \
		exit 1; \
	fi
