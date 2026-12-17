# Each target is one step of the lecture, run in a container; nothing
# needs a local Python install. Run the steps in the order `make help`
# lists them, starting with `make up`.

# Why: step services live in the "steps" profile so a plain `up` starts
# only bob and the wire; every target below runs through this prefix.
COMPOSE := docker compose --profile steps

# Why: the reader's own crib is a phrase whose leading and trailing
# spaces matter (" Elizabeth" is not "Elizabeth"). Make drops leading
# spaces after `?=`, so the default is built from a variable that holds
# exactly one space.
empty :=
space := $(empty) $(empty)
CRIB ?= $(space)Elizabeth

# Why: the one number the scenario is drawn from (which messages are
# sent, how long the short key is). The pads themselves never depend on
# it: they come from the operating system's random source.
SEED ?= 1

.DEFAULT_GOAL := help
.PHONY: help up check-up keys otp break-otp proof restart break-cribdrag break-restart cribdrag snapshot break-snapshot disk break-disk verify report figures isolation e2e test clean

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
# instead of reusing a byte. A pad carries one session: running this
# again without `make keys` sends nothing and seals nothing. The disk
# half follows: the vault seals the sample folder under a pad as long as
# itself, then opens it again and compares a SHA-256 per file.
otp: check-up ## Send messages under a one-time pad, then seal and open the disk
	$(COMPOSE) run --rm alice app send otp
	$(COMPOSE) run --rm vault app seal otp
	$(COMPOSE) run --rm vault app open otp

# Why: the control. Every attack of this lab, aimed at the pad used
# properly, in eve's container: she holds only the capture and the
# read-only image, so what she prints is what these attacks produced.
# The decoy key shows the limit of any attack on c alone: the same
# ciphertext opens to any message of its length.
break-otp: check-up ## Eve aims every attack at the one-time pad
	$(COMPOSE) run --rm eve app break otp

# Why: perfect secrecy is shown here, by counting every case with exact
# fractions, in eve's container: she needs no key and no message, only
# the English byte counts baked into the image.
proof: check-up ## Check perfect secrecy by counting every case
	$(COMPOSE) run --rm eve app proof

# Why: the first shortcut. Every message starts again at pad offset 0,
# so all twenty share the same key bytes; bob still reads them all.
restart: check-up ## Send 20 messages that all start at pad offset 0
	$(COMPOSE) run --rm alice app send restart

# Why: eve's first attack on the restarted pad. She sees only the two
# ciphertexts, XORs them (the pad cancels) and slides each known phrase
# along; the capture is all she reads.
break-cribdrag: check-up ## Eve drags known phrases over two restarted messages
	$(COMPOSE) run --rm eve app break cribdrag

# Why: her second attack uses all twenty messages at once: every column
# of the capture shares one pad byte, and only the right byte makes the
# column read like English.
break-restart: check-up ## Eve solves all restarted messages column by column
	$(COMPOSE) run --rm eve app break restart

# Why: the reader's own guess. Make itself drops spaces at the start of
# a value given on the command line, so `CRIB=" Mr. Darcy"` arrives as
# "Mr. Darcy" and the leading space is lost. To keep it, wrap the phrase
# in double quotes inside the single quotes: CRIB='" Mr. Darcy"'. The
# recipe removes that one pair of quotes, then hands the phrase to the
# program in one quoted argument, so inner spaces survive and a leading
# dash is not read as an option. The default is the first phrase of the
# lab's list (CRIBS in src/app/tuning.py); a listed phrase need not occur
# in the two messages of your seed, and then the drag finds nothing (on
# seed 1 the phrase that occurs is " Mr. Darcy"). A literal $$ in a
# phrase must be written $$$$, because Make reads one $$ as the start of
# a variable.
export CRIB
cribdrag: check-up ## Drag your own phrase: make cribdrag CRIB='" Mr. Darcy"'
	@c="$$CRIB"; case "$$c" in \"*\") c="$${c#\"}"; c="$${c%\"}";; esac; \
	$(COMPOSE) run --rm eve app cribdrag --crib="$$c"

# Why: the shortcut for disks. Two snapshots of the folder, before and
# after one small file is added, are sealed under the SAME pad from
# offset 0; opening them proves each is still a valid image on its own.
snapshot: check-up ## Seal two snapshots of the folder under one pad, then open both
	$(COMPOSE) run --rm vault app seal snapshot
	$(COMPOSE) run --rm vault app open snapshot

# Why: eve's third attack. She XORs the two snapshots: the pad cancels,
# and where the first one held zero padding the difference is the new
# file itself, header and all. She holds no key, only the two images
# (mounted read-only).
break-snapshot: check-up ## Eve reads the added file from the two snapshots
	$(COMPOSE) run --rm eve app break snapshot

# Why: the last shortcut. A short key is cycled over every sector, so
# the same key bytes meet the archive again and again; opening it shows
# the disk still works, which is exactly why this mistake is easy to make.
disk: check-up ## Seal the folder under a short repeating key, then open it
	$(COMPOSE) run --rm vault app seal repeat
	$(COMPOSE) run --rm vault app open repeat

# Why: eve's last attack, by two routes that never share a step. One
# measures Hamming distances between the image and itself to find the
# key length, then scores each key byte against English; the other reads
# the key straight off the archive's zero padding. If both print the
# same key, the disk is open. Only the read-only image reaches her.
break-disk: check-up ## Eve finds the repeating key from statistics and from the padding
	$(COMPOSE) run --rm eve app break disk

# Why: Eve cannot tell whether she succeeded; the verifier, the one role
# that holds both the real pads and her findings, judges every break,
# confirms the control held and checks the theory against measurements.
verify: check-up ## Judge every break against the real pads and check the theory
	$(COMPOSE) run --rm verifier app verify

# Why: the last measurement of the lecture. The verifier alone holds
# the message source and the output folder, so it runs the column solve
# on 2 to 20 messages that share one test pad and writes a plot and a
# table to ./output for the reader to read; nothing asserts them.
report: check-up ## Plot how much a shared pad leaks as messages are added
	$(COMPOSE) run --rm verifier app report

# Why: the README's figures are drawn from the lab's own XOR on the hand
# examples, so they cannot drift from the code; the verifier is the role
# that mounts the output folder.
figures: check-up ## Draw the README's figures of XOR and the one-time pad
	$(COMPOSE) run --rm verifier app figures

# Why: Eve is only fair if she really sees nothing but ciphertext; this
# audits the rendered Compose file for any key, plaintext, seed or
# network she could reach.
isolation: check-up ## Audit that Eve has no keys, plaintext, seed or network
	$(COMPOSE) config --format json | $(COMPOSE) run --rm -T verifier app check-isolation

# Why: one command that walks the whole lecture on five seeds and fails
# loudly if any step, break, check or wall does not hold, and that runs
# the breaks twice to show Eve's findings are byte-identical.
e2e: ## Run every step on five seeds and verify them (two to four minutes)
	./scripts/e2e.sh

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
