# Each target is one step of the lecture, run in a container; nothing
# needs a local Python install. Run the steps in the order `make help`
# lists them. Bring the lab up first: docker compose up -d --build

# Why: the one number every key is drawn from, so a walk can be repeated.
SEED ?= 1

# Why: step services live in the "steps" profile so a plain `up` starts
# only bob and the wire; every target below runs through this prefix.
COMPOSE := docker compose --profile steps

.DEFAULT_GOAL := help
.PHONY: help keys caesar break-caesar substitution break-substitution \
	vigenere break-vigenere disk break-disk control break-control test clean

# Why: a reader who types `make` should see the steps in lecture order.
help: ## List the lecture steps in order
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-20s %s\n", $$1, $$2}'

# Why: every later step needs the keys, and one seed makes them repeatable.
keys: ## Draw all keys from SEED (default 1)
	$(COMPOSE) run --rm alice app keys --seed $(SEED)

# Why: the first cipher, a shift, sent through the tapped wire.
caesar: ## Send 20 messages under Caesar
	$(COMPOSE) run --rm alice app send caesar

# Why: Eve needs only the capture to break a shift.
break-caesar: ## Break Caesar from the capture
	$(COMPOSE) run --rm eve app break caesar

# Why: 26! keys, yet letter statistics still give the key away.
substitution: ## Send 20 messages under substitution
	$(COMPOSE) run --rm alice app send substitution

# Why: hill climbing on the captured ciphertext, no key needed.
break-substitution: ## Break substitution from the capture
	$(COMPOSE) run --rm eve app break substitution

# Why: a repeating key flattens letter frequencies, but not its period.
vigenere: ## Send 20 messages under Vigenere
	$(COMPOSE) run --rm alice app send vigenere

# Why: the key length shows in the columns' index of coincidence.
break-vigenere: ## Break Vigenere from the capture
	$(COMPOSE) run --rm eve app break vigenere

# Why: a disk holds bytes, not letters; sealing then opening proves the
# vault is lossless before Eve attacks it.
disk: ## Seal the sample folder into two images, then open them
	$(COMPOSE) run --rm vault app seal
	$(COMPOSE) run --rm vault app open

# Why: known plaintext at both ends of an archive gives the key away.
break-disk: ## Break both disk images
	$(COMPOSE) run --rm eve app break disk

# Why: the control case, a one-time key as long as its message.
control: ## Send one message under a one-time key
	$(COMPOSE) run --rm alice app send control

# Why: the attacks that work above must fail here.
break-control: ## Try to break the one-time key (fails)
	$(COMPOSE) run --rm eve app break control

# Why: the whole quality gate (lint, format, types, dependencies, tests)
# in a container; --build keeps the image current.
test: ## Run the quality gate
	$(COMPOSE) run --rm --build test

# Why: a clean slate between walks, so one never leaks into the next.
clean: ## Stop the lab and delete keys, captures, images and output
	docker compose --profile steps down --volumes --remove-orphans
	find output -mindepth 1 ! -name .gitkeep -delete
