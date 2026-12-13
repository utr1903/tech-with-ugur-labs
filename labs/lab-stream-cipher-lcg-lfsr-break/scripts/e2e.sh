#!/usr/bin/env bash
# The lab, unattended: the quality gate passes, the lab starts, and
# Eve's isolation holds both in the rendered Compose file and on the
# real filesystems. Exits non-zero at the first failure and says which
# step it was, and then leaves the lab and its volumes in place so the
# failure can be inspected (run `make clean` afterwards). On success
# the lab is cleaned up; `E2E_KEEP=1` keeps it.
set -euo pipefail

# Why: every `make` below must run in the lab folder, wherever the
# script was started from.
cd "$(dirname "$0")/.."

# Where the run is, so a failure can name it.
CURRENT_STEP="-"

# Why: the last line must always say how the run went, whether it
# finished or died halfway. The lab is cleaned up only on success.
finish() {
  local status=$?
  trap - EXIT
  echo
  if [ "$status" -ne 0 ]; then
    echo "e2e FAILED at step: ${CURRENT_STEP}"
    echo "The lab is left running for inspection; run \`make clean\` when done."
  else
    echo "e2e summary: every step passed, ${SECONDS}s"
    if [ "${E2E_KEEP:-0}" = "1" ]; then
      echo "E2E_KEEP=1: leaving the lab running."
    else
      # A failed cleanup must not turn a passed run into a failed one, but
      # it must not pass unnoticed either.
      make clean >/dev/null 2>&1 ||
        echo "Warning: \`make clean\` failed; run it again by hand."
    fi
  fi
  exit "$status"
}
trap finish EXIT

# Runs one make target and remembers it, so a failure names the step.
run_step() {
  CURRENT_STEP="make $*"
  make "$@"
}

# Why: the same checks as the quality gate must pass before anything
# runs, so a broken build is caught first.
run_step test

run_step up

# Why: Eve's isolation is the premise of every result, so the rendered
# Compose file is audited before she attacks anything.
run_step isolation

# Why: the audit reads the configuration; this looks at the real
# filesystems. Each path must first EXIST for a role that really mounts
# it, so a mistyped path cannot make the absence test pass vacuously.
CURRENT_STEP="alice must see the messages and the keys"
docker compose --profile steps run --rm alice \
  sh -c 'test -e /app/corpus/messages.txt && test -e /app/keys'
CURRENT_STEP="the verifier must see the sample folder"
docker compose --profile steps run --rm verifier sh -c 'test -e /app/sample-folder'
CURRENT_STEP="eve must not see the plaintext, the keys or the samples"
docker compose --profile steps run --rm eve sh -c \
  'test ! -e /app/corpus/messages.txt && test ! -e /app/keys \
    && test ! -e /app/sample-folder'
CURRENT_STEP="-"
