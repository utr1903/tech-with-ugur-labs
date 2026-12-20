#!/usr/bin/env bash
# The whole lecture, unattended, from a clean build: the quality gate, the
# tour, every derivation in both formats, every case solved with both
# elements, an unknown case refused, every check, the convergence and
# locking studies, every figure compared byte for byte with images/, and
# the files copied from part 2 compared with part 2's. Exits non-zero at the first failure and says which
# step it was, then leaves the images and output in place so the failure can
# be inspected (run `make clean` afterwards).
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
SOLVES=0
FIGURES=0
FIGURE_COUNT=12
ELEMENTS=(t3 q4)

# Why: the last line must always say how the run went, whether it
# finished or died halfway. The lab is cleaned up only on success.
finish() {
  local status=$?
  trap - EXIT
  echo
  if [ "$status" -ne 0 ]; then
    echo "e2e FAILED at step: ${CURRENT_STEP}"
  fi
  echo "e2e summary: ${DERIVATIONS} derivations, ${SOLVES} solves," \
    "${FIGURES} figures"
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
  echo "e2e total time: ${SECONDS}s"
  exit "$status"
}
trap finish EXIT

# Prints a message and fails the current step.
fail() {
  echo "$*"
  exit 1
}

# Prints the heading of the next step.
heading() {
  echo
  echo "=== $* ==="
}

# Runs one make target and remembers it, so a failure names the step.
# Why: stdin comes from /dev/null so no Compose run can wait on, or
# swallow, the terminal's input.
run_step() {
  CURRENT_STEP="make $*"
  make "$@" </dev/null
}

# Prints the names in a listing: the program prints a heading ending in
# ':' and then one name per line.
# Why: the catalogues are read from the program itself, so they are
# never repeated here.
names_in() {
  printf '%s\n' "$1" | sed -e '/:$/d' -e '/^[[:space:]]*$/d' -e 's/^[[:space:]]*//'
}

# Counts the lines of an answer that are real content: not blank and
# not a JSON log line.
# Why: a log line or a heading alone must not pass for an answer.
content_lines() {
  printf '%s\n' "$1" | awk '!/^[[:space:]]*$/ && !/^\{/' | wc -l | tr -d ' '
}

# Fails unless a derivation (text or latex) has real content: a title
# and at least two more lines, and for LaTeX a $$ block.
check_derivation() {
  local out=$1 format=$2
  [ "$(content_lines "$out")" -ge 3 ] || fail "The derivation has no content beyond its title."
  if [ "$format" = "latex" ]; then
    case "$out" in
      *'$$'*) ;;
      *) fail "The LaTeX derivation has no \$\$ block." ;;
    esac
  fi
}

# Fails unless a solve printed its displacement table and its reactions.
check_solve() {
  local out=$1
  case "$out" in
    *'displacements at the shown nodes'*'reactions, the support force'*) ;;
    *) fail "The solve printed no displacement table and reactions." ;;
  esac
}

heading "1. the quality gate"
run_step test

heading "2. build and tour"
run_step up

# Why: a file left by an earlier run must not satisfy a check below.
# `make up` has just built the image, so the container can empty the
# folder even when an earlier run on a Linux engine left files there that
# belong to root.
CURRENT_STEP="empty output/"
make -s empty-output </dev/null

# Why: every topic must derive in both formats, and an empty answer is
# a silent failure.
heading "3. every derivation, text and LaTeX"
CURRENT_STEP="make derive (list the topics)"
listing=$(make -s derive </dev/null | tr -d '\r') || fail "make derive could not list the topics."
topics=$(names_in "$listing")
[ -n "$topics" ] || fail "make derive listed no topics."
while read -r topic; do
  for format in text latex; do
    CURRENT_STEP="make derive TOPIC=${topic} FORMAT=${format}"
    out=$(make -s derive TOPIC="$topic" FORMAT="$format" </dev/null | tr -d '\r') ||
      fail "The derivation failed."
    check_derivation "$out" "$format"
    DERIVATIONS=$((DERIVATIONS + 1))
  done
done <<EOF
$topics
EOF
echo "${DERIVATIONS} derivations printed (every topic, text and LaTeX)."

# Why: every case must solve with both elements at its default mesh; a
# refused or empty solve is a failure.
heading "4. every case, both elements"
CURRENT_STEP="make solve (list the cases)"
listing=$(make -s solve </dev/null | tr -d '\r') || fail "make solve could not list the cases."
cases=$(names_in "$listing")
[ -n "$cases" ] || fail "make solve listed no cases."
while read -r case_name; do
  for element in "${ELEMENTS[@]}"; do
    CURRENT_STEP="make solve CASE=${case_name} ELEMENT=${element}"
    out=$(make -s solve CASE="$case_name" ELEMENT="$element" </dev/null | tr -d '\r') ||
      fail "The solve failed."
    check_solve "$out"
    SOLVES=$((SOLVES + 1))
  done
done <<EOF
$cases
EOF
echo "${SOLVES} solves finished (every case, both elements)."

# Why: a case that does not exist must be refused with one plain line
# naming the valid cases and a non-zero exit, never a traceback.
CURRENT_STEP="make solve CASE=plate (must be refused)"
if out=$(make -s solve CASE=plate </dev/null 2>/dev/null | tr -d '\r'); then
  fail "make solve CASE=plate exited 0."
fi
[ "$(content_lines "$out")" -eq 1 ] || fail "The refusal was not one line: ${out}"
case "$out" in
  *plate*patch*) ;;
  *) fail "The refusal does not name the case and the valid ones: ${out}" ;;
esac
echo "An unknown case is refused in one line: ${out}"

heading "5. every check"
run_step check

heading "6. convergence and locking"
run_step converge
run_step locking

# Why: the figures are drawn from the lab's own numbers and come out the
# same on every run, so a fresh drawing must equal the committed copy
# byte for byte; a difference means images/ is stale.
heading "7. the figures against images/"
run_step figures
CURRENT_STEP="count the figures"
committed=$(find images -maxdepth 1 -name '*.svg' | wc -l | tr -d ' ')
drawn=$(find output -maxdepth 1 -name '*.svg' | wc -l | tr -d ' ')
[ "$committed" -eq "$FIGURE_COUNT" ] || fail "Expected ${FIGURE_COUNT} SVG files in images/, found ${committed}."
[ "$drawn" -eq "$FIGURE_COUNT" ] || fail "Expected ${FIGURE_COUNT} SVG files in output/, found ${drawn}."
for path in images/*.svg; do
  name=$(basename "$path")
  CURRENT_STEP="compare output/${name} with images/${name}"
  if ! cmp -s "output/${name}" "images/${name}"; then
    fail "output/${name} differs from the committed images/${name}."
  fi
  FIGURES=$((FIGURES + 1))
done
echo "The ${FIGURES} figures equal the committed copies in images/."

# Why: the answer key and the Cholesky solver are part 2's files, copied
# unchanged; they are compared only when part 2 sits beside this lab.
heading "8. files copied from part 2"
CURRENT_STEP="compare with part 2's files"
part2="../lab-bar-finite-elements"
if [ -d "$part2" ]; then
  diff -r --exclude=__pycache__ src/answer_key "$part2/src/answer_key" ||
    fail "src/answer_key differs from part 2's."
  cmp src/app/numeric/cholesky.py "$part2/src/app/numeric/cholesky.py" ||
    fail "cholesky.py differs from part 2's."
  echo "answer_key and cholesky.py equal part 2's."
else
  echo "part 2 not present: skipped"
fi
CURRENT_STEP="-"

heading "9. clean up"
