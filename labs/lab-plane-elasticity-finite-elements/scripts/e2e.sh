#!/usr/bin/env bash
# The lecture so far, unattended, from a clean build: the quality gate, the
# image, and the files copied from part 2 compared with part 2's. Exits
# non-zero at the first failure and says which step it was.
set -euo pipefail

# Why: every `make` below must run in the lab folder, wherever the
# script was started from.
cd "$(dirname "$0")/.."
[ -f Makefile ] && [ -f compose.yaml ] && [ -d output ] || {
  echo "Not the lab folder: $(pwd)"
  exit 1
}

CURRENT_STEP="-"

# Why: the last line must always say how the run went; the lab is cleaned
# up only on success, and E2E_KEEP=1 keeps it.
finish() {
  local status=$?
  trap - EXIT
  if [ "$status" -ne 0 ]; then
    echo "e2e FAILED at step: ${CURRENT_STEP}"
    echo "The lab is left in place for inspection; run \`make clean\` when done."
  elif [ "${E2E_KEEP:-0}" != "1" ]; then
    if ! make clean </dev/null >/dev/null 2>&1; then
      echo "Cleanup failed; run \`make clean\` yourself."
      status=1
    fi
  fi
  echo "e2e summary: ${SECONDS}s"
  exit "$status"
}
trap finish EXIT

# Runs one make target and remembers it, so a failure names the step.
run_step() {
  CURRENT_STEP="make $*"
  make "$@" </dev/null
}

run_step test
run_step up

# Why: the answer key and the Cholesky solver are part 2's files, copied
# unchanged; they are compared only when part 2 sits beside this lab.
CURRENT_STEP="compare with part 2's files"
part2="../lab-bar-finite-elements"
if [ -d "$part2" ]; then
  diff -r --exclude=__pycache__ src/answer_key "$part2/src/answer_key" ||
    { echo "src/answer_key differs from part 2's."; exit 1; }
  cmp src/app/numeric/cholesky.py "$part2/src/app/numeric/cholesky.py" ||
    { echo "cholesky.py differs from part 2's."; exit 1; }
  echo "answer_key and cholesky.py equal part 2's."
else
  echo "part 2 not present: skipped"
fi
CURRENT_STEP="-"
