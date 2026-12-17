# Each target is one step of the lecture, run in a container; nothing
# needs a local Python install. Run the steps in the order `make help`
# lists them, starting with `make up`.

# Why: step services live in the "steps" profile so a plain `up` starts
# only bob and the wire; every target below runs through this prefix.
COMPOSE := docker compose --profile steps

# Why: the one number the scenario is drawn from (which messages are
# sent, how long the LFSR is). The keys themselves never depend on it:
# they come from the operating system's random source.
SEED ?= 1

.DEFAULT_GOAL := help
.PHONY: help up check-up check-seed keys lcg break-lcg lcg-secret break-lcg-secret lfsr break-lfsr disk break-disk theory control break-control verify report figures isolation e2e test clean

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
	@docker image inspect stream-cipher-lcg-lfsr:local >/dev/null 2>&1 || \
		{ echo "The lab is not built: run \`make up\` first."; exit 1; }

# Why: `make keys` clears every volume, so a mistyped SEED (0, -1, abc,
# or nothing) must stop it before anything is removed, with one line.
# A plain shell `case`, which GNU Make 3.81 runs as it is.
check-seed:
	@case '$(SEED)' in \
		''|*[!0-9]*) ok=no ;; \
		*[1-9]*) ok=yes ;; \
		*) ok=no ;; \
	esac; \
	if [ "$$ok" = no ]; then \
		echo "SEED must be a whole number of 1 or more, such as SEED=1, not '$(SEED)'; nothing was cleared."; \
		exit 1; \
	fi

# Why: new keys mean a new session. Every volume (keys, captures, disk
# images, findings) is removed first, so nothing from an earlier run can
# be mistaken for this one; bob and the wire then start fresh.
keys: check-seed check-up ## Start a clean slate and draw every generator key (scenario from SEED, default 1)
	docker compose --profile steps down --volumes --remove-orphans
	docker compose up -d --wait
	$(COMPOSE) run --rm alice app keys --seed $(SEED)
	@echo "Previous captures, images and findings were cleared."

# Why: step 1, the LCG with the public modulus 2^32 on the wire. Alice
# encrypts every message with the next keystream bytes and bob checks
# each one decrypts; run it twice and the second run continues where
# the first stopped, because a keystream byte is never used again.
lcg: check-up ## Send messages under an LCG with the public modulus 2^32
	$(COMPOSE) run --rm alice app send lcg

# Why: eve solves the multiplier and increment from the header of the
# first message, then reads every other message. She runs in her own
# container, which sees the capture and nothing that holds a key.
break-lcg: check-up ## Eve rebuilds the LCG from one known header and reads the rest
	$(COMPOSE) run --rm eve app break lcg

# Why: step 2, the same channel with the modulus kept secret too; only
# the generator under the messages changes, not the way they travel.
lcg-secret: check-up ## Send messages under an LCG with a secret modulus
	$(COMPOSE) run --rm alice app send lcg-secret

# Why: eve finds the modulus with a gcd first, then solves as in step 1,
# from the same capture-only container.
break-lcg-secret: check-up ## Eve finds the secret modulus with a gcd, then the rest
	$(COMPOSE) run --rm eve app break lcg-secret

# Why: step 3, an LFSR of secret length, taps and state on the wire,
# sent the same way as the two LCGs so only the keystream differs.
lfsr: check-up ## Send messages under an LFSR of secret length, taps and state
	$(COMPOSE) run --rm alice app send lfsr

# Why: Berlekamp-Massey gives eve the length, taps and state from the
# header bits of the first message, without her being told the length.
# She runs in her own container, which sees the capture and nothing that
# holds a key.
break-lfsr: check-up ## Eve rebuilds the LFSR from the header with Berlekamp-Massey
	$(COMPOSE) run --rm eve app break lfsr

# Why: step 4, the folder packed into one tar archive and sealed once
# under each generator. One keystream runs over the whole image from its
# first byte, and `open` then decrypts each image and checks every file
# against the sample folder. Sealing twice under the same keys is refused
# (a keystream is used once); `make keys` draws new ones.
disk: check-up ## Seal the folder under the LCG and under the LFSR, then open both
	$(COMPOSE) run --rm vault app seal disk
	$(COMPOSE) run --rm vault app open disk

# Why: eve reads the keystream off the zero blocks at the end of each
# image, solves the generator there and runs it backwards to the first
# byte. She runs in her own container, which sees the sealed images
# (read-only) and nothing that holds a key or the original files.
break-disk: check-up ## Eve reads the keystream at the end of each image and runs it backwards
	$(COMPOSE) run --rm eve app break disk

# Why: step 5, exact counting that backs the attacks with theory. It is
# pure arithmetic with nothing to read or keep, so it runs as eve, who
# already has no keys, no plaintext and no network, and needs no mount.
theory: check-up ## Count and measure what the attacks rely on
	$(COMPOSE) run --rm eve app theory

# Why: step 6, the same channel under a hash-counter keystream, the
# control that the two solvers are aimed at later. It runs the wire half
# first, then the disk half: the same folder sealed under the
# hash-counter keystream and opened again, so the control is held to
# exactly the checks the two generators were.
control: check-up ## Send messages and seal the folder under a hash-counter keystream
	$(COMPOSE) run --rm alice app send control
	$(COMPOSE) run --rm vault app seal control
	$(COMPOSE) run --rm vault app open control

# Why: both solvers run against the control's capture and image and print
# what they returned. She runs in her own container, which sees the
# capture and the sealed images (read-only) and nothing that holds a key.
break-control: check-up ## Eve aims both solvers at the hash-counter keystream
	$(COMPOSE) run --rm eve app break control

# Why: Eve cannot compare her findings with the truth, because she never
# sees it. The verifier, the one role that holds both the real keys and
# her findings, prints each comparison and exits non-zero if any differs.
verify: check-up ## Compare Eve's findings with the real keys, messages and folder
	$(COMPOSE) run --rm verifier app verify

# Why: the closing measurement, a plot and a table in ./output. It draws
# its own fresh keys and reads no session, but it runs from the image
# `make up` builds, so it sits behind `check-up` like every other step.
report: check-up ## Plot linear complexity profiles and tabulate recovery against known bytes
	$(COMPOSE) run --rm reporter app report

# Why: the figures in the README and the post are drawn from the lab's
# own generators on the hand examples, never typed; this redraws them.
# The files come out the same on every run, so e2e compares them with
# the committed copies in images/.
figures: check-up ## Draw the README's figures of the LCG and the LFSR into output/
	$(COMPOSE) run --rm reporter app figures

# Why: Eve is only fair if she really sees nothing but ciphertext; this
# audits the rendered Compose file for any key, plaintext, seed or
# network she could reach.
isolation: check-up ## Audit that Eve has no keys, plaintext, seed or network
	$(COMPOSE) config --format json | $(COMPOSE) run --rm -T verifier app check-isolation

# Why: one command that walks the whole lecture on five seeds and fails
# loudly if any step, break, check or wall does not hold; it probes
# Eve's walls from inside the containers, runs the breaks twice to show
# her findings are byte-identical, and cleans up after itself like
# `make clean` (KEEP=1 keeps the lab for inspection).
e2e: ## Run every step on five seeds and verify them (about five minutes); ends by deleting the lab's volumes, images and output/ (KEEP=1 keeps them)
	./scripts/e2e.sh

# Why: the whole quality gate (lint, format, types, dependencies, tests)
# in a container; --build keeps the image current.
test: ## Run the quality gate
	$(COMPOSE) run --rm --build test

# Why: a clean slate between walks, so one never leaks into the next.
# --rmi all also removes both lab images, the one `make up` builds
# (stream-cipher-lcg-lfsr:local) and the one `make test` builds
# (stream-cipher-lcg-lfsr-test); an image that is already gone is skipped.
clean: ## Stop the lab; delete its volumes, output and both lab images
	docker compose --profile steps down --volumes --remove-orphans --rmi all
	find output -mindepth 1 ! -name .gitkeep -delete
