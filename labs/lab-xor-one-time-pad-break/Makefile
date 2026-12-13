# Each target is one step of the lecture, run in a container; nothing
# needs a local Python install. Run the steps in the order `make help`
# lists them, starting with `make up`.

# Why: step services live in the "steps" profile so a plain `up` starts
# only bob and the wire; every target below runs through this prefix.
COMPOSE := docker compose --profile steps

# Why: the one number the scenario is drawn from (which messages are
# sent, how long the short key is). The pads themselves never depend on
# it: they come from the operating system's random source.
SEED ?= 1

.DEFAULT_GOAL := help
.PHONY: help up check-up keys otp proof restart snapshot disk test clean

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

# Why: new pads mean a new session. Every volume (keys, captures, disk
# images, findings) is removed first, so nothing from an earlier run can
# be mistaken for this one; bob and the wire then start fresh.
keys: check-up ## Start a clean slate and draw every pad (scenario from SEED, default 1)
	docker compose --profile steps down --volumes --remove-orphans
	docker compose up -d --wait
	$(COMPOSE) run --rm alice app keys --seed $(SEED)
	@echo "Previous captures, images and findings were cleared."

# Why: the control comes first. Every message takes pad bytes never
# used before, so when the pad runs out alice refuses the next message
# instead of reusing a byte; running it again without `make keys`
# sends only what still fits, or nothing. The disk half follows: the
# vault seals the sample folder under a pad as long as itself, then
# opens it again and compares a SHA-256 per file.
otp: check-up ## Send messages under a one-time pad, then seal and open the disk
	$(COMPOSE) run --rm alice app send otp
	$(COMPOSE) run --rm vault app seal otp
	$(COMPOSE) run --rm vault app open otp

# Why: perfect secrecy is shown here, by counting every case with exact
# fractions, in eve's container: she needs no key and no message, only
# the English byte counts baked into the image.
proof: check-up ## Check perfect secrecy by counting every case
	$(COMPOSE) run --rm eve app proof

# Why: the first shortcut. Every message starts again at pad offset 0,
# so all twenty share the same key bytes; bob still reads them all.
restart: check-up ## Send 20 messages that all start at pad offset 0
	$(COMPOSE) run --rm alice app send restart

# Why: the shortcut for disks. Two snapshots of the folder, before and
# after one small file is added, are sealed under the SAME pad from
# offset 0; opening them proves each is still a valid image on its own.
snapshot: check-up ## Seal two snapshots of the folder under one pad, then open both
	$(COMPOSE) run --rm vault app seal snapshot
	$(COMPOSE) run --rm vault app open snapshot

# Why: the last shortcut. A short key is cycled over every sector, so
# the same key bytes meet the archive again and again; opening it shows
# the disk still works, which is exactly why this mistake is easy to make.
disk: check-up ## Seal the folder under a short repeating key, then open it
	$(COMPOSE) run --rm vault app seal repeat
	$(COMPOSE) run --rm vault app open repeat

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
