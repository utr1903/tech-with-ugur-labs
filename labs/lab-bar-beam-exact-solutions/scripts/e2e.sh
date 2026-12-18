#!/usr/bin/env bash
# The whole lecture, unattended, from a clean build: the quality gate,
# every check, every derivation in both formats, every figure compared
# byte for byte with images/, the answer key compared with src/answer_key
# and the key imported with SymPy blocked. Exits non-zero at the first
# failure and says which step it was, then leaves the images and output
# in place so the failure can be inspected (run `make clean` afterwards).
# On success the lab is cleaned up; `E2E_KEEP=1` keeps it.
set -euo pipefail

# Why: every `make` below must run in the lab folder, wherever the
# script was started from.
cd "$(dirname "$0")/.."
[ -f Makefile ] && [ -f compose.yaml ] && [ -d output ] || {
  echo "Not the lab folder: $(pwd)"
  exit 1
}

# Where the run is, so a failure can name it.
CURRENT_STEP="-"
DERIVATIONS=0
FIGURES=0
KEY_MODULES=0

# Why: the last line must always say how the run went, whether it
# finished or died halfway. The lab is cleaned up only on success.
finish() {
  local status=$?
  trap - EXIT
  echo
  if [ "$status" -ne 0 ]; then
    echo "e2e FAILED at step: ${CURRENT_STEP}"
  fi
  echo "e2e summary: ${DERIVATIONS} derivations, ${FIGURES} figures," \
    "${KEY_MODULES} key modules, ${SECONDS}s"
  if [ "$status" -ne 0 ]; then
    echo "The lab is left in place for inspection; run \`make clean\` when done."
  elif [ "${E2E_KEEP:-0}" = "1" ]; then
    echo "E2E_KEEP=1: leaving the lab in place."
  else
    # Why: a cleanup that fails must not pass for a clean finish.
    if ! make clean </dev/null >/dev/null 2>&1; then
      echo "Cleanup failed; run \`make clean\` yourself."
      status=1
    fi
  fi
  exit "$status"
}
trap finish EXIT

# Prints a message and fails the current step.
fail() {
  echo "$*"
  exit 1
}

# Runs one make target and remembers it, so a failure names the step.
# Why: stdin comes from /dev/null so no Compose run can wait on, or
# swallow, the terminal's input.
run_step() {
  CURRENT_STEP="make $*"
  make "$@" </dev/null
}

# Why: the same checks as the quality gate must pass before anything
# runs, so a broken build is caught first.
run_step test
run_step up

# Why: a file left by an earlier run must not satisfy a check below.
# Nothing before this point reads or writes output/, and `make up` has
# just built the image, so the container can empty the folder even when
# an earlier run on a Linux engine left files there that belong to root.
CURRENT_STEP="empty output/"
make -s empty-output </dev/null

run_step check
run_step compare

# Why: the pair list comes from `make cases` itself, so the catalogue
# is never repeated here. Each line is "<case>  <theory>,<theory>".
# -s keeps make from echoing the Compose command into the list.
CURRENT_STEP="make cases"
cases_output=$(make -s cases </dev/null | tr -d '\r')
[ -n "$cases_output" ] || fail "make cases printed nothing."

# Why: every (case, theory) pair must derive in both formats, and an
# empty answer or a LaTeX answer without a $$ block is a silent failure.
while read -r case_name theories; do
  [ -n "$case_name" ] || continue
  for theory in $(echo "$theories" | tr ',' ' '); do
    for format in text latex; do
      CURRENT_STEP="make derive CASE=${case_name} THEORY=${theory} FORMAT=${format}"
      # Why: compose reads stdin, which would swallow the rest of the list.
      out=$(make -s derive CASE="$case_name" THEORY="$theory" FORMAT="$format" </dev/null | tr -d '\r')
      [ -n "$out" ] || fail "The derivation printed nothing."
      if [ "$format" = "latex" ]; then
        case "$out" in
          *'$$'*) ;;
          *) fail "The LaTeX derivation has no \$\$ block." ;;
        esac
      fi
      DERIVATIONS=$((DERIVATIONS + 1))
    done
  done
done <<EOF
$cases_output
EOF
CURRENT_STEP="count the derivations"
[ "$DERIVATIONS" -eq 32 ] || fail "Expected 32 derivations (16 pairs, 2 formats), ran ${DERIVATIONS}."
echo "All 16 pairs derived in text and LaTeX."

# Why: the README's figures are drawn from the exact solutions and come
# out the same on every run, so a fresh drawing must equal the committed
# copy byte for byte; a difference means images/ is stale.
run_step figures
CURRENT_STEP="count the figures"
committed=$(find images -maxdepth 1 -name '*.svg' | wc -l | tr -d ' ')
drawn=$(find output -maxdepth 1 -name '*.svg' | wc -l | tr -d ' ')
[ "$committed" -eq 15 ] || fail "Expected 15 SVG files in images/, found ${committed}."
[ "$drawn" -eq 15 ] || fail "Expected 15 SVG files in output/, found ${drawn}."
for path in images/*.svg; do
  name=$(basename "$path")
  CURRENT_STEP="compare output/${name} with images/${name}"
  if ! cmp -s "output/${name}" "images/${name}"; then
    fail "output/${name} differs from the committed images/${name}."
  fi
  FIGURES=$((FIGURES + 1))
done
echo "The ${FIGURES} figures equal the committed copies in images/."

# Why: the committed answer key must be what the generator writes now.
run_step key
CURRENT_STEP="compare output/answer_key with src/answer_key"
if ! diff -r -x __pycache__ output/answer_key src/answer_key; then
  fail "The generated key differs from the committed src/answer_key."
fi
KEY_MODULES=$(find src/answer_key -maxdepth 1 -name '*.py' ! -name '__init__.py' | wc -l | tr -d ' ')
[ "$KEY_MODULES" -eq 16 ] || fail "Expected 16 solution modules in src/answer_key, found ${KEY_MODULES}."
echo "The generated answer key equals src/answer_key (${KEY_MODULES} solution modules)."

# Why: the key promises to need nothing but the standard library, so it
# is imported inside the image with SymPy made unimportable and every
# solution is evaluated at mid-span; NumPy must not be pulled in either.
CURRENT_STEP="import the answer key with SymPy blocked"
docker compose --profile steps run --rm -T lab python -c '
import math
import sys

sys.modules["sympy"] = None
import answer_key

assert len(answer_key.SOLUTIONS) == 16, len(answer_key.SOLUTIONS)
for (case, theory), solution in answer_key.SOLUTIONS.items():
    values = {name: 1.0 for name in solution.parameters}
    if "alpha" in values:
        values["alpha"] = 0.5
    for field, function in solution.fields.items():
        value = function(0.5, **values)
        assert math.isfinite(value), (case, theory, field, value)
assert "numpy" not in sys.modules, "numpy was imported"
print(len(answer_key.SOLUTIONS), "solutions evaluated at x = L/2")
' </dev/null || fail "The answer key does not import and evaluate without SymPy."
echo "The answer key imports with SymPy blocked."
CURRENT_STEP="-"
