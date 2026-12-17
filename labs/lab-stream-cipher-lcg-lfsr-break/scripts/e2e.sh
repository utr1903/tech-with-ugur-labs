#!/usr/bin/env bash
# The whole lecture, unattended, on five seeds. Every step runs; each
# one's exit code is checked first and the lines it computes second; the
# verifier judges every break; Eve's walls are probed from inside the
# containers; a second run of the breaks must give byte-identical
# findings; and a second run of each sending step must continue the
# keystream, while a second seal must refuse. Every check prints one PASS
# or FAIL line and the script stops at the first FAIL, naming the seed and
# the step. The lab is cleaned up on every exit; `KEEP=1` keeps it so a
# failing seed can be inspected (run `make clean` afterwards).
#
# Written for the bash 3.2 and GNU Make 3.81 that macOS ships: indexed
# arrays only, no `mapfile`, and nothing that needs the GNU versions of
# the usual tools.
# The probes pass shell code, in single quotes on purpose, to a shell
# inside a container: it must expand there, not here.
# shellcheck disable=SC2016
set -euo pipefail

# Why: every `make` below must run in the lab folder, wherever the
# script was started from.
cd "$(dirname "$0")/.."

# Why: five different seeds mean five different scenarios (which messages
# are sent, how long the LFSR is), and every `make keys` draws new keys,
# so a break that works by luck on one seed cannot pass them all.
SEEDS=(1 2 3 4 5)

# The register lengths a seed chooses from: seed n uses entry (n - 1)
# mod 4. Written out here, not read from the code, so a wrong length in
# the code is caught by this script and not copied by it.
LFSR_LENGTHS=(61 89 107 127)

# The breaks, which the repeat check runs a second time.
BREAKS=(break-lcg break-lcg-secret break-lfsr break-disk break-control)

# Where the run is, and how it is going, so a failure can name it.
CURRENT_SEED="-"
CURRENT_STEP="-"
CHECKS=0
PASSED=0
PASSED_SEEDS=0
REPEATABLE="not reached"
# The output and exit code of the last `make` step.
OUT=""
RC=0

# Why: the last line must always say how the run went, whether it
# finished or died halfway, and the lab must not be left running unless
# KEEP=1 asks for it.
finish() {
  local status=$?
  trap - EXIT
  echo
  if [ "$status" -ne 0 ]; then
    echo "e2e FAILED at seed ${CURRENT_SEED}, step: ${CURRENT_STEP}"
    # Not "N of 5 seeds passed": a later failure must not sit under it.
    echo "e2e summary: the run stopped; seeds completed: ${PASSED_SEEDS}," \
      "repeatable findings: ${REPEATABLE}," \
      "checks passed: ${PASSED} of ${CHECKS}, ${SECONDS}s"
  else
    echo "e2e summary: ${PASSED_SEEDS} of ${#SEEDS[@]} seeds passed," \
      "repeatable findings: ${REPEATABLE}," \
      "checks passed: ${PASSED} of ${CHECKS}, ${SECONDS}s"
  fi
  if [ "${KEEP:-0}" = "1" ]; then
    echo "KEEP=1: leaving the lab as it is; run \`make clean\` when done."
  else
    if [ "$status" -ne 0 ]; then
      echo "The lab is being cleaned up; \`KEEP=1 make e2e\` keeps it for inspection."
    fi
    # A failed cleanup must not turn a passed run into a failed one, but
    # it must not pass unnoticed either.
    make clean >/dev/null 2>&1 ||
      echo "Warning: \`make clean\` failed; run it again by hand."
  fi
  exit "$status"
}
trap finish EXIT

# ---- checks: each prints exactly one PASS or FAIL line ----

# Records a passed check.
pass() {
  CHECKS=$((CHECKS + 1))
  PASSED=$((PASSED + 1))
  echo "PASS  $1"
}

# Records a failed check and stops the run; the trap says where.
fail() {
  CHECKS=$((CHECKS + 1))
  echo "FAIL  $1"
  exit 1
}

# Passes if the command given after the description succeeds.
check() {
  local description=$1
  shift
  if "$@"; then pass "$description"; else fail "$description"; fi
}

# ---- steps: run one make target and keep its output for the checks ----

# Runs `make <args>`, shows its output and keeps it in OUT; the exit code
# is left in RC, so a step that must fail can be told from one that must
# not. Output is captured and then printed so the checks below can read
# it and the log still shows it.
run() {
  CURRENT_STEP="make $*"
  RC=0
  OUT=$(make "$@" 2>&1) || RC=$?
  printf '%s\n' "$OUT"
}

# Runs a make target that must exit 0.
run_ok() {
  run "$@"
  check "make $* exits 0" test "$RC" -eq 0
}

# Runs a make target that must exit non-zero.
run_fails() {
  run "$@"
  check "make $* exits non-zero" test "$RC" -ne 0
}

# Passes if the last step's output has a line matching the pattern. A
# here-string, not a pipe: `grep -q` quits early and a pipe into it would
# die of SIGPIPE under pipefail.
output_has() {
  check "$1" grep -Eq "$2" <<<"$OUT"
}

# Passes if the last step's output has no line matching the pattern.
output_lacks() {
  if grep -Eq "$2" <<<"$OUT"; then fail "$1"; else pass "$1"; fi
}

# How many lines of the last step's output match the pattern.
count_lines() {
  grep -Ec "$1" <<<"$OUT" || true
}

# The first capture group of the first output line matching, or nothing.
first_group() {
  # `|| true`: head may close the pipe early, which is not a failure here.
  sed -nE "s/$1/\\1/p" <<<"$OUT" | head -n 1 || true
}

# Why: bob's receipt is the "it works" check: every message sent must
# have been opened. The step computes the line from bob's receipt, and a
# count of zero is not a pass.
assert_bob_opened_all() {
  local received sent
  received=$(first_group '^bob opened ([0-9]+) of [0-9]+ messages$')
  sent=$(first_group '^bob opened [0-9]+ of ([0-9]+) messages$')
  check "bob opened ${received:-?} of ${sent:-?} messages" \
    test -n "$received" -a "$received" = "$sent" -a "$sent" -gt 0
}

# Why: the keystream intervals of the frames must be disjoint and must
# continue where the persisted offset says; the step computes both lines.
assert_keystream_chain() {
  output_has "each message starts where the previous one ended" \
    '^each message starts where the previous one ended: yes$'
  output_has "bytes used equal the end of the last message" \
    '^bytes used so far equal the end of the last message: yes$'
}

# Why: a wire step that ran before must continue the keystream: its first
# message starts at the byte where the last run stopped, which is more
# than 0, and the step says which byte that is.
assert_continues() {
  local first said
  first=$(first_group '^ +1 +([0-9]+) +[0-9]+ +[0-9a-f]+.*$')
  said=$(first_group '^continues at keystream byte ([0-9]+);.*$')
  check "second run continues at byte ${said:-?}, first offset ${first:-?}" \
    test -n "$first" -a "$first" -gt 0 -a "$first" = "$said"
}

# Why: the sealed images must open to exactly the sample folder. `open`
# prints one row per file and image; every row must say yes. $1 is how
# many rows are expected (four files per image).
assert_files_match() {
  check "every opened file matches the sample folder ($1 rows)" \
    test "$(count_lines '[0-9a-f]{64} +yes$')" -eq "$1"
  output_lacks "no opened file differs from the sample folder" \
    '[0-9a-f]{64} +no$'
}

# Why: a wire break must reproduce the header of every other message;
# the step prints how many of how many.
assert_reproduces_headers() {
  local got of
  got=$(first_group '^The rebuilt generator reproduces the header of ([0-9]+) of [0-9]+ other messages$')
  of=$(first_group '^The rebuilt generator reproduces the header of [0-9]+ of ([0-9]+) other messages$')
  check "the rebuilt generator reproduces ${got:-?} of ${of:-?} other headers" \
    test -n "$got" -a "$got" = "$of" -a "$of" -gt 0
}

# Why: the verifier ends with a totals line computed from every row. All
# rows must match and no target may be "not run".
assert_verified() {
  local passed total
  passed=$(first_group '^checks passed: ([0-9]+) of [0-9]+; targets not run: none$')
  total=$(first_group '^checks passed: [0-9]+ of ([0-9]+); targets not run: none$')
  check "verify: ${passed:-?} of ${total:-?} rows match, no target not run" \
    test -n "$passed" -a "$passed" = "$total" -a "$total" -gt 0
}

# A sending step's checks: bob opened every message, and the keystream
# intervals chain.
assert_wire_ok() {
  assert_bob_opened_all
  assert_keystream_chain
}

# ---- filesystem and network probes: what each role can and cannot touch ----

# Runs a shell command in a fresh container of a step service, with the
# service's real mounts and no image entry point in the way.
in_service() {
  docker compose --profile steps run --rm -T --entrypoint sh "$1" -c "$2" \
    >/dev/null 2>&1
}

# Passes if the command succeeds inside the service. The positive probes
# come first, so a mistyped path cannot make an absence test pass for the
# wrong reason.
probe_can() {
  CURRENT_STEP="probe: $2"
  check "$2" in_service "$1" "$3"
}

# Passes if the command FAILS inside the service: what it tries is
# forbidden there.
probe_cannot() {
  CURRENT_STEP="probe: $2"
  if in_service "$1" "$3"; then fail "$2"; else pass "$2"; fi
}

# The same, in a service that is already running (bob and the wire).
probe_running_cannot() {
  CURRENT_STEP="probe: $2"
  if docker compose exec -T "$1" sh -c "$3" >/dev/null 2>&1; then
    fail "$2"
  else
    pass "$2"
  fi
}

# Runs a shell command in a service that is already running.
in_running() {
  docker compose exec -T "$1" sh -c "$2" >/dev/null 2>&1
}

# Passes if the command succeeds inside a running service: the positive
# control for the probes below, which would otherwise pass vacuously if
# the service were down, misnamed or the exec itself failed.
probe_running_can() {
  CURRENT_STEP="probe: $2"
  check "$2" in_running "$1" "$3"
}

# A command that succeeds only if a TCP connection to $1:$2 opens.
connects() {
  echo "python -c 'import socket; socket.create_connection((\"$1\", $2), 2)'"
}

# Why: the audit reads the configuration; this looks at the real
# filesystems and the real network of the containers, with every volume
# holding a finished session. Each positive probe shows that a path
# exists for a role that mounts it.
probe_walls() {
  # What the roles that must see something do see.
  probe_can alice "alice sees the messages and the keys" \
    'test -s /app/corpus/messages.txt && test -e /app/keys/scenario.json'
  probe_can alice "alice reaches the wire" "$(connects wire 9001)"
  probe_can alice "alice reaches bob" "$(connects bob 9000)"
  probe_can verifier "the verifier sees the keys, the findings and the sample folder" \
    'test -e /app/keys/scenario.json && test -d /app/findings && test -d /app/sample-folder'
  probe_can vault "the vault sees the keys, the images and the sample folder" \
    'test -e /app/keys/scenario.json && test -s /app/disk/sealed.json && test -d /app/sample-folder'
  probe_can eve "eve reads the capture" 'test -s /app/capture/lcg.jsonl'
  probe_can eve "eve reads the disk images and the seal record" \
    'test -s /app/disk/disk-lcg.img && test -s /app/disk/sealed.json'
  probe_can eve "eve writes her own findings" \
    'touch /app/findings/probe && rm /app/findings/probe'

  # What eve cannot see: no key, no plaintext source, no folder. Each
  # command below succeeds only if she CAN see it.
  probe_cannot eve "eve cannot read the keys volume" \
    'test -e /app/keys || cat /app/keys/scenario.json'
  # The same find must locate a file she may read (the seal record), so
  # an empty result for the keys means they are not there.
  probe_can eve "eve's find locates the seal record she may read" \
    'test -n "$(find / \( -path /proc -o -path /sys \) -prune -o -name sealed.json -print)"'
  probe_cannot eve "eve cannot find a key or sent record anywhere" \
    'test -n "$(find / \( -path /proc -o -path /sys \) -prune -o \( -name "key-*.json" -o -name "sent-*.json" -o -name used.json -o -name scenario.json \) -print)"'
  probe_cannot eve "eve cannot read the messages source" 'test -e /app/corpus'
  probe_cannot eve "eve cannot read the sample folder" 'test -e /app/sample-folder'
  probe_cannot eve "eve has no seed or secret in her environment" \
    'env | grep -Eiq "seed|secret|token|^key"'

  # What eve cannot change: the capture and the sealed images.
  probe_cannot eve "eve cannot write the capture volume" 'touch /app/capture/probe && rm -f /app/capture/probe'
  probe_cannot eve "eve cannot overwrite a captured session" \
    ': >> /app/capture/lcg.jsonl'
  probe_cannot eve "eve cannot write the disk volume" 'touch /app/disk/probe && rm -f /app/disk/probe'
  probe_cannot eve "eve cannot overwrite a sealed image" \
    ': >> /app/disk/disk-lcg.img'
  probe_cannot eve "eve cannot change the seal record" \
    ': >> /app/disk/sealed.json'

  # What eve cannot reach: no route at all, so no wire and no bob.
  probe_can eve "eve's routing table is empty" \
    'test "$(wc -l < /proc/net/route)" -le 1'
  probe_cannot eve "eve cannot reach the wire" "$(connects wire 9001)"
  probe_cannot eve "eve cannot reach bob" "$(connects bob 9000)"

  # The other roles keep to their own walls too.
  probe_cannot verifier "the verifier cannot write the findings it judges" \
    'touch /app/findings/probe && rm -f /app/findings/probe'
  probe_cannot verifier "the verifier cannot write the keys" \
    'touch /app/keys/probe && rm -f /app/keys/probe'
  probe_cannot vault "the vault cannot write the keys" \
    'touch /app/keys/probe && rm -f /app/keys/probe'
  # bob and the wire are running: each negative probe has a positive
  # control that must succeed in the same service first.
  probe_running_can bob "bob reads the keys" 'test -e /app/keys/scenario.json'
  probe_running_cannot bob "bob cannot write the keys" \
    'touch /app/keys/probe && rm -f /app/keys/probe'
  probe_running_can wire "the wire writes its capture folder" \
    'touch /app/capture/.probe && rm -f /app/capture/.probe'
  probe_running_cannot wire "the wire holds no keys" 'test -e /app/keys'
}

# ---- the findings, byte for byte ----

# Why: the checksum of every findings file, taken inside the verifier
# because that is a role that mounts the findings volume read-only.
findings_sums() {
  docker compose --profile steps run --rm -T verifier \
    sh -c 'cd /app/findings && sha256sum *.json'
}

# ---- one seed: every step of the lecture, then the verdict ----

# $1: the seed. Draws keys, runs every step and its break, then verifies.
run_seed() {
  local seed=$1 expected
  CURRENT_SEED="$seed"
  echo
  echo "=================== seed ${seed} of ${#SEEDS[@]} ==================="

  # Why: new keys wipe every volume, so no seed inherits another's state.
  run_ok keys SEED="$seed"
  expected=${LFSR_LENGTHS[$(((seed - 1) % ${#LFSR_LENGTHS[@]}))]}
  output_has "make keys prints the LFSR length L = ${expected} for seed ${seed}" \
    "^  LFSR length +L = ${expected}\$"

  run_ok lcg
  assert_wire_ok
  run_ok break-lcg
  assert_reproduces_headers

  run_ok lcg-secret
  assert_wire_ok
  run_ok break-lcg-secret
  assert_reproduces_headers

  run_ok lfsr
  assert_wire_ok
  run_ok break-lfsr
  assert_reproduces_headers

  # Both images, four files each, every one equal to the sample folder.
  run_ok disk
  assert_files_match 8
  run_ok break-disk
  check "both images' first header reads ustar after the solve (2 lines)" \
    test "$(count_lines "^The first header's magic reads ustar: yes\$")" -eq 2

  # The control: a wire half, then the folder sealed and opened under the
  # hash-counter keystream, held to the same checks as the generators.
  run_ok control
  assert_wire_ok
  assert_files_match 4
  run_ok break-control
  check "both solvers print their held-out counts (2 lines)" \
    test "$(count_lines '^  held-out bits matched +[0-9]+ of [0-9]+, where guessing gives about')" -eq 2

  run_ok verify
  assert_verified
}

# ---- the run ----

# Why: the same checks as the quality gate must pass before anything
# runs, so a broken build is caught first.
run_ok test

run_ok up

# Why: Eve's isolation is the premise of every result below, so the
# rendered Compose file is audited before she attacks anything.
run_ok isolation
output_has "the isolation audit passed 10 of 10 checks" '^10 of 10 checks passed$'

# Why: the theory step counts what the attacks rely on. Items 1 to 4
# each end in a computed check, and it exits non-zero if one is false;
# item 5 (the gcd rate beside 1/zeta(h)) is an estimate, reported only.
run_ok theory
output_has "the theory step's four checks held" '^theory checks that held: 4 of 4$'
output_lacks "no theory check printed no" ': no( \(.*\))?$'

for seed in "${SEEDS[@]}"; do
  run_seed "$seed"
  # Why: the first seed leaves every volume populated (capture, images,
  # findings, keys), so the probes read real files.
  if [ "$seed" = "${SEEDS[0]}" ]; then
    echo
    echo "=================== walls, probed on seed ${seed} ==================="
    probe_walls
  fi
  PASSED_SEEDS=$((PASSED_SEEDS + 1))
done

# Why: Eve's attacks use no clock and no entropy, so breaking the same
# capture again must give the same bytes. The last seed's state is still
# there.
LAST_SEED="${SEEDS[${#SEEDS[@]} - 1]}"
CURRENT_SEED="${LAST_SEED} (repeat)"
echo
echo "=================== repeat the breaks on seed ${LAST_SEED} ==================="
CURRENT_STEP="checksum the findings"
before=$(findings_sums)
check "the findings hold files to compare" test -n "$before"
# Why: identical bytes only prove repeatability if the second run wrote
# them. Eve is the one role that can write the findings, so she deletes
# them, and the verifier confirms they are gone before the breaks rerun.
CURRENT_STEP="delete the findings"
docker compose --profile steps run --rm -T eve sh -c 'rm -f /app/findings/*.json'
CURRENT_STEP="confirm the findings are gone"
check "the findings are deleted before the breaks run again" \
  docker compose --profile steps run --rm -T verifier \
  sh -c 'test -d /app/findings && test -z "$(ls -A /app/findings)"'
for step in "${BREAKS[@]}"; do
  run_ok "$step"
done
CURRENT_STEP="checksum the findings again"
after=$(findings_sums)
CURRENT_STEP="compare the findings of both runs"
if [ "$before" != "$after" ]; then
  REPEATABLE="NO"
  echo "The findings differ between the two runs:"
  diff <(echo "$before") <(echo "$after") || true
  fail "the findings are byte-identical after rerunning every break"
fi
REPEATABLE="yes"
pass "the findings are byte-identical after rerunning every break"

# Why: the same keys used again continue the keystream; they never
# restart it. A second send must say where it continues, and until the
# break runs again the verifier must be able to FAIL: the old finding
# describes bytes alice has now used. This proves a verifier that can
# say no.
CURRENT_SEED="${LAST_SEED} (second run)"
echo
echo "=================== second runs on seed ${LAST_SEED} ==================="
run_ok lcg
assert_wire_ok
assert_continues
echo "the next verify is expected to fail: its lcg finding is from before this second send"
run_fails verify
output_has "verify names the break to run again" 'run make break-lcg again$'
run_ok break-lcg
run_ok verify
assert_verified

# Why: the other sending steps continue the same way, and each break still
# passes the verifier afterwards. The control's second run also tries to
# seal its image again, which is refused and does not fail the step.
for session in lcg-secret lfsr control; do
  run_ok "$session"
  assert_wire_ok
  assert_continues
  if [ "$session" = "control" ]; then
    output_has "the second seal of the control image is refused" \
      'already sealed under these keys'
  fi
  run_ok "break-${session}"
done
run_ok verify
assert_verified

# Why: a keystream is used once, so a second `make disk` seals nothing
# new. It still exits 0 (the refusal is the lecture's point, not an
# error), the images still open to the sample folder, and the verdict
# stands.
run_ok disk
output_has "the second seal of the disk images is refused" \
  'already sealed under these keys'
assert_files_match 8
run_ok verify
assert_verified

# Why: the report is the lecture's closing step; both files must exist
# and hold something, or the step silently produced nothing. They land in
# the lab's own output folder on the host.
CURRENT_SEED="-"
run_ok report
check "output/linear-complexity.png exists and is not empty" \
  test -s output/linear-complexity.png
check "output/known-bytes.csv exists and is not empty" \
  test -s output/known-bytes.csv

# Why: the README's figures are drawn by the lab's own generators and
# come out the same on every run, so a fresh drawing must equal the
# committed copy byte for byte; a difference means images/ is stale.
run_ok figures
for figure in lcg-words.svg lfsr-steps.svg lfsr-xor.svg; do
  check "output/${figure} equals the committed images/${figure}" \
    cmp -s "output/${figure}" "images/${figure}"
done
CURRENT_STEP="-"
