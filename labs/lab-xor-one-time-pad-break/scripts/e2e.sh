#!/usr/bin/env bash
# The lab, unattended: the quality gate passes, the image builds and
# bob and the wire start, then everything is cleaned up again. Exits
# non-zero at the first failure and says which step it was, and then
# leaves the lab in place so it can be inspected (run `make clean`
# afterwards). On success the lab is cleaned up; `E2E_KEEP=1` keeps it.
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
  elif [ "${E2E_KEEP:-0}" = "1" ]; then
    echo "e2e passed in ${SECONDS}s. E2E_KEEP=1: leaving the lab running."
  else
    CURRENT_STEP="make clean"
    make clean
    echo "e2e passed in ${SECONDS}s."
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

# Why: bob and the wire must build and report healthy, or no later
# step could reach them.
run_step up
