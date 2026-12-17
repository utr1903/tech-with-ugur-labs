#!/usr/bin/env bash
# The whole lecture, unattended, on five seeds: every step runs, every
# break is judged by the verifier, a second run of the breaks must give
# byte-identical findings, and a second run of the one-time pad must
# refuse. Exits non-zero at the first failure and says which seed and
# step it was, and then leaves the lab and its volumes in place so the
# failing seed can be inspected (run `make clean` afterwards). On
# success the lab is cleaned up; `E2E_KEEP=1` keeps it.
set -euo pipefail

# Why: every `make` below must run in the lab folder, wherever the
# script was started from.
cd "$(dirname "$0")/.."

# Why: five different seeds mean five different scenarios (which messages
# are sent, how long the short key is), and every `make keys` draws new
# pads, so a break that works by luck on one seed cannot pass them all.
SEEDS=(1 2 3 4 5)

# The lecture's steps in order; each break follows the step it attacks.
STEPS=(
  otp break-otp
  proof
  restart break-cribdrag break-restart
  snapshot break-snapshot
  disk break-disk
)

# The break steps alone, which the repeatability check runs a second time.
BREAKS=(break-otp break-cribdrag break-restart break-snapshot break-disk)

# Where the run is, so a failure can name it.
CURRENT_SEED="-"
CURRENT_STEP="-"
PASSED_SEEDS=0
REPEATABLE="not reached"

# Why: the last line must always say how the run went, whether it
# finished or died halfway. The lab is cleaned up only on success.
finish() {
  local status=$?
  trap - EXIT
  echo
  if [ "$status" -ne 0 ]; then
    echo "e2e FAILED at seed ${CURRENT_SEED}, step: ${CURRENT_STEP}"
  fi
  echo "e2e summary: ${PASSED_SEEDS} of ${#SEEDS[@]} seeds passed," \
    "repeatable findings: ${REPEATABLE}, ${SECONDS}s"
  # Why: a failure is only useful if its state survives, so the lab is
  # cleaned up on success alone.
  if [ "$status" -ne 0 ]; then
    echo "The lab is left running for inspection; run \`make clean\` when done."
  elif [ "${E2E_KEEP:-0}" = "1" ]; then
    echo "E2E_KEEP=1: leaving the lab running."
  else
    # A failed cleanup must not turn a passed run into a failed one, but
    # it must not pass unnoticed either.
    make clean >/dev/null 2>&1 ||
      echo "Warning: \`make clean\` failed; run it again by hand."
  fi
  exit "$status"
}
trap finish EXIT

# Runs one make target and remembers it, so a failure names the step.
run_step() {
  CURRENT_STEP="make $*"
  make "$@"
}

# Why: the checksum of every findings file, taken inside the verifier
# because that is the one role that mounts the findings volume read-only.
findings_sums() {
  docker compose --profile steps run --rm -T verifier \
    sh -c 'cd /app/findings && sha256sum *.json'
}

# Why: the same checks as the quality gate must pass before anything
# runs, so a broken build is caught first.
CURRENT_STEP="make test"
make test

run_step up

# Why: Eve's isolation is the premise of every result below, so the
# rendered Compose file is audited before she attacks anything.
CURRENT_STEP="make isolation"
make isolation

# Why: the audit reads the configuration; this looks at the real
# filesystems. Each path must first EXIST for a role that really mounts
# it, so a mistyped path cannot make the absence test pass vacuously.
CURRENT_STEP="alice must see the messages and the keys"
docker compose --profile steps run --rm alice \
  sh -c 'test -e /app/corpus/messages.txt && test -e /app/keys'
CURRENT_STEP="the verifier must see the sample folder"
docker compose --profile steps run --rm verifier sh -c 'test -e /app/sample-folder'
CURRENT_STEP="the vault must see the added note"
docker compose --profile steps run --rm vault sh -c 'test -e /app/sample-addition'
CURRENT_STEP="eve must not see the plaintext, the keys or the samples"
docker compose --profile steps run --rm eve sh -c \
  'test ! -e /app/corpus/messages.txt && test ! -e /app/keys \
    && test ! -e /app/sample-folder && test ! -e /app/sample-addition'

for seed in "${SEEDS[@]}"; do
  CURRENT_SEED="$seed"
  echo
  echo "=================== seed ${seed} of ${#SEEDS[@]} ==================="
  # Why: new keys wipe every volume, so no seed inherits another's state.
  run_step keys SEED="$seed"
  for step in "${STEPS[@]}"; do
    run_step "$step"
  done
  run_step verify
  PASSED_SEEDS=$((PASSED_SEEDS + 1))
done

# Why: Eve's attacks use no clock and no entropy, so breaking the same
# capture again must give the same bytes. Seed 5's state is still there.
LAST_SEED="${SEEDS[${#SEEDS[@]} - 1]}"
CURRENT_SEED="${LAST_SEED} (repeat)"
echo
echo "=================== repeat the breaks on seed ${LAST_SEED} ==================="
CURRENT_STEP="checksum the findings"
before=$(findings_sums)
# Why: identical bytes only prove repeatability if the second run wrote
# them. Eve is the one role that can write the findings, so she deletes
# them, and the verifier confirms they are gone before the breaks rerun.
CURRENT_STEP="delete the findings"
docker compose --profile steps run --rm -T eve sh -c 'rm -f /app/findings/*.json'
CURRENT_STEP="confirm the findings are gone"
docker compose --profile steps run --rm -T verifier \
  sh -c 'test -d /app/findings && test -z "$(ls -A /app/findings)"'
for step in "${BREAKS[@]}"; do
  CURRENT_STEP="make ${step} (second run)"
  make "$step" >/dev/null
done
CURRENT_STEP="checksum the findings again"
after=$(findings_sums)
CURRENT_STEP="compare the findings of both runs"
if [ "$before" != "$after" ]; then
  REPEATABLE="NO"
  echo "The findings differ between the two runs:"
  diff <(echo "$before") <(echo "$after") || true
  exit 1
fi
REPEATABLE="yes"
echo "The findings are identical after rerunning every break."

# Why: a pad carries one session, so a second `make otp` must send
# nothing and seal nothing. It still exits 0 (a refusal is the lecture's
# point, not an error), and both refusals are checked on their own:
# alice's "nothing sent" and the vault's "already sealed". The session
# the verifier judges must stay intact.
CURRENT_SEED="${LAST_SEED} (second otp)"
CURRENT_STEP="make otp (second run) must refuse"
second=$(make otp)
echo "$second"
if ! grep -q "nothing sent" <<<"$second"; then
  echo "On the second run of the one-time pad alice did not refuse to send."
  exit 1
fi
if ! grep -q "already sealed" <<<"$second"; then
  echo "On the second run of the one-time pad the vault did not refuse to seal."
  exit 1
fi
run_step verify

# Why: the report is the lecture's closing step; both files must exist
# and hold something, or the step silently produced nothing. The
# verifier is the one role that mounts the output folder.
run_step report
CURRENT_STEP="check the report files"
docker compose --profile steps run --rm -T verifier \
  sh -c 'test -s /app/output/accuracy-vs-messages.png && test -s /app/output/sweep.md'
echo "The report wrote its plot and its table."

# Why: the README's figures are drawn by the lab's own XOR and come out
# the same on every run, so a fresh drawing must equal the committed copy
# byte for byte; a difference means images/ is stale.
run_step figures
for figure in xor-byte.svg otp-message.svg pad-reuse.svg crib-drag.svg key-cycle.svg; do
  CURRENT_STEP="compare output/${figure} with images/${figure}"
  if ! cmp -s "output/${figure}" "images/${figure}"; then
    echo "output/${figure} differs from the committed images/${figure}."
    exit 1
  fi
done
echo "The figures equal the committed copies in images/."
CURRENT_SEED="-"
CURRENT_STEP="-"
