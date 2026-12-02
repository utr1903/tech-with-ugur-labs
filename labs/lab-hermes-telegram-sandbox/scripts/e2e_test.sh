#!/usr/bin/env bash
# Tests e2e.sh with a stub `docker` (the harness) and a stub isolation.sh.
set -euo pipefail

lab="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

mkdir -p "$tmp/lab/scripts" "$tmp/bin"
cp "$lab/scripts/e2e.sh" "$tmp/lab/scripts/e2e.sh"

# Stub harness: logs the command, fails the ones listed in STUB_FAIL.
cat >"$tmp/bin/docker" <<'STUB'
#!/usr/bin/env bash
printf '%s\n' "$*" >>"$(dirname "$0")/calls.log"
cmd="${*: -1}"
for bad in $STUB_FAIL; do [[ "$cmd" == "$bad" ]] && exit 1; done
exit 0
STUB
cat >"$tmp/lab/scripts/isolation.sh" <<'STUB'
#!/usr/bin/env bash
echo "isolation" >>"$(dirname "$0")/../../bin/calls.log"
for bad in $STUB_FAIL; do [[ "$bad" == isolation ]] && exit 1; done
exit 0
STUB
chmod +x "$tmp/bin/docker" "$tmp/lab/scripts/isolation.sh"

fail() { echo "FAIL: $1" >&2; exit 1; }
run() {
  rm -f "$tmp/bin/calls.log"
  (cd "$tmp/lab" && PATH="$tmp/bin:$PATH" STUB_FAIL="$1" ./scripts/e2e.sh 2>&1)
}
order() { sed 's/.* //' "$tmp/bin/calls.log" | paste -sd' ' -; }

# Case 1: all green -> exit 0, every step in order, harness via compose run.
out="$(run "")" || fail "all green should pass: $out"
[[ "$(order)" == "check scope agent coding isolation ssrf egress-log" ]] || fail "wrong order: $(order)"
grep -q "compose run --rm --build --no-deps harness check" "$tmp/bin/calls.log" || fail "harness not run via compose run --build --no-deps"
for step in check scope agent coding isolation ssrf egress-log; do
  [[ "$out" == *"PASS $step"* ]] || fail "no 'PASS $step'"
done
[[ "$out" == *"7 passed, 0 failed"* ]] || fail "no summary: $out"

# Case 2: two failures -> later steps still run, summary names them, exit 1.
if out="$(run "agent isolation")"; then fail "failures should exit 1"; fi
[[ "$(order)" == "check scope agent coding isolation ssrf egress-log" ]] || fail "stopped early: $(order)"
[[ "$out" == *"FAIL agent"* && "$out" == *"FAIL isolation"* ]] || fail "no FAIL lines: $out"
[[ "$out" == *"5 passed, 2 failed: agent isolation"* ]] || fail "bad summary: $out"

echo "PASS: e2e.sh"
