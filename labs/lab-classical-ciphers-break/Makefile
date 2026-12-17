# Each target is one step of the lecture, run in a container; nothing
# needs a local Python install. Run the steps in the order `make help`
# lists them, starting with `make up`.

# Why: the one number every key is drawn from, so a walk can be repeated.
SEED ?= 1

# Why: step services live in the "steps" profile so a plain `up` starts
# only bob and the wire; every target below runs through this prefix.
COMPOSE := docker compose --profile steps

.DEFAULT_GOAL := help
.PHONY: help up check-up keys caesar break-caesar substitution break-substitution \
	vigenere break-vigenere disk break-disk control break-control verify report figures isolation e2e \
	test clean

# Why: a reader who types `make` should see the steps in lecture order.
help: ## List the lecture steps in order
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | grep -v '^help' | awk -F':.*## ' '{printf "  %-20s %s\n", $$1, $$2}'

# Why: builds the one shared image and starts bob and the wire, which
# every later step talks to. Run it once, before anything else.
up: ## Build the lab image and start bob and the wire
	docker compose up -d --build --wait

# Why: without the image a step would die with a Docker message that
# does not say what to do; this names the step instead.
check-up:
	@docker image inspect classical-ciphers:local >/dev/null 2>&1 || \
		{ echo "The lab is not built: run \`make up\` first."; exit 1; }

# Why: new keys mean a new session. Every volume (keys, captures, disk
# images, findings) is removed first, so nothing from an earlier seed
# can be mistaken for this one; bob and the wire then start fresh.
keys: check-up ## Start a clean slate and draw all keys from SEED (default 1)
	docker compose --profile steps down --volumes --remove-orphans
	docker compose up -d --wait
	$(COMPOSE) run --rm alice app keys --seed $(SEED)
	@echo "Previous captures, images and findings were cleared."

# Why: the first cipher, a shift, sent through the tapped wire.
caesar: check-up ## Send 20 messages under Caesar
	$(COMPOSE) run --rm alice app send caesar

# Why: Eve needs only the capture to break a shift.
break-caesar: check-up ## Break Caesar from the capture
	$(COMPOSE) run --rm eve app break caesar

# Why: 26! keys, yet letter statistics still give the key away.
substitution: check-up ## Send 20 messages under substitution
	$(COMPOSE) run --rm alice app send substitution

# Why: hill climbing on the captured ciphertext, no key needed.
break-substitution: check-up ## Break substitution from the capture
	$(COMPOSE) run --rm eve app break substitution

# Why: a repeating key flattens letter frequencies, but not its period.
vigenere: check-up ## Send 20 messages under Vigenere
	$(COMPOSE) run --rm alice app send vigenere

# Why: the key length shows in the columns' index of coincidence.
break-vigenere: check-up ## Break Vigenere from the capture
	$(COMPOSE) run --rm eve app break vigenere

# Why: a disk holds bytes, not letters; sealing then opening proves the
# vault is lossless before Eve attacks it.
disk: check-up ## Seal the sample folder into two images, then open them
	$(COMPOSE) run --rm vault app seal
	$(COMPOSE) run --rm vault app open

# Why: known plaintext at both ends of an archive gives the key away.
break-disk: check-up ## Break both disk images
	$(COMPOSE) run --rm eve app break disk

# Why: the control case, a one-time key as long as its message.
control: check-up ## Send one message under a one-time key
	$(COMPOSE) run --rm alice app send control

# Why: the attacks that work above must fail here.
break-control: check-up ## Try to break the one-time key (fails)
	$(COMPOSE) run --rm eve app break control

# Why: Eve's attacks only count if the verifier, who alone holds both
# the truth and her findings, confirms each one succeeded (or, for the
# control, failed).
verify: check-up ## Judge every break against the real keys
	$(COMPOSE) run --rm verifier app verify

# Why: the verifier alone holds the keys and the book, so it draws how
# the index of coincidence falls with key length and measures how much
# traffic each break needs; both land in ./output for the reader to read.
report: check-up ## Plot the index of coincidence and tabulate traffic needed
	$(COMPOSE) run --rm verifier app report

# Why: the README's figures of Caesar, substitution and Vigenère are drawn
# by the lab's own ciphers on the hand examples, never typed in; they land
# in ./output and come out the same on every run.
figures: check-up ## Draw the README's figures of the three ciphers
	$(COMPOSE) run --rm verifier app figures

# Why: Eve is only fair if she really sees nothing but ciphertext; this
# audits the rendered Compose file for any key, plaintext, seed or
# network she could reach.
isolation: check-up ## Audit that Eve has no keys, plaintext, seed or network
	$(COMPOSE) config --format json | $(COMPOSE) run --rm -T verifier app check-isolation

# Why: one command that walks the whole lecture on five seeds and
# fails loudly if any break, check or wall does not hold.
e2e: ## Run every step on five seeds and verify them (about three minutes)
	./scripts/e2e.sh

# Why: the whole quality gate (lint, format, types, dependencies, tests)
# in a container; --build keeps the image current.
test: ## Run the quality gate
	$(COMPOSE) run --rm --build test

# Why: a clean slate between walks, so one never leaks into the next.
# --rmi all also removes both lab images, the one `make up` builds and
# the one `make test` builds; an image that is already gone is skipped.
clean: ## Stop the lab; delete its volumes, output and both lab images
	docker compose --profile steps down --volumes --remove-orphans --rmi all
	find output -mindepth 1 ! -name .gitkeep -delete
