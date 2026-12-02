#!/usr/bin/env bash
# Tests telegram_check.sh with a stub `docker` on PATH that plays the
# Hermes container. Checks the token is only ever expanded inside it.
set -euo pipefail

lab="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

mkdir -p "$tmp/lab/scripts" "$tmp/bin"
cp "$lab/scripts/telegram_check.sh" "$tmp/lab/scripts/telegram_check.sh"

# Stub docker: `compose exec -T hermes sh -c <script> [args]`. Records the
# script, then answers like the container would.
#   STUB_TOKEN   set | unset | down (the container is not running)
#   STUB_GETME   what the getMe pipeline prints
#   STUB_GETME_RC  its exit code
cat >"$tmp/bin/docker" <<'STUB'
#!/usr/bin/env bash
printf '%s\n' "$*" >>"$(dirname "$0")/argv.log"
[[ "$STUB_TOKEN" != down ]] || { echo "service hermes is not running" >&2; exit 1; }
script=""
while (($#)); do [[ "$1" == -c ]] && { script="$2"; break; }; shift; done
case "$script" in
  *getMe*) printf '%s\n' "$STUB_GETME"; exit "${STUB_GETME_RC:-0}" ;;
  *) [[ "$STUB_TOKEN" == set ]] && echo set || echo unset ;;
esac
STUB
chmod +x "$tmp/bin/docker"

fail() { echo "FAIL: $1" >&2; exit 1; }
run() {
  rm -f "$tmp/bin/argv.log"
  (cd "$tmp/lab" && PATH="$tmp/bin:$PATH" TELEGRAM_BOT_TOKEN=host-secret-777 "$@" ./scripts/telegram_check.sh 2>&1)
}

# Case 1: no token -> skipped, exit 0, no getMe call.
out="$(run env STUB_TOKEN=unset)" || fail "no token should exit 0"
[[ "$out" == *skipped* ]] || fail "no 'skipped': $out"
grep -q getMe "$tmp/bin/argv.log" && fail "getMe called without a token"

# Case 2: token works -> ok @username, token expanded in the container only.
out="$(run env STUB_TOKEN=set STUB_GETME="ok @fake_lab_bot")" || fail "ok should exit 0: $out"
[[ "$out" == *"ok @fake_lab_bot"* ]] || fail "no ok line: $out"
# The token is expanded by the container's shell into curl's config on
# stdin (`--config -`), so it is in neither the host's nor curl's argv.
# shellcheck disable=SC2016  # the literal, unexpanded variable is what we look for
grep -qF '"$TELEGRAM_BOT_TOKEN" | curl' "$tmp/bin/argv.log" || fail "token not piped to curl by the container"
grep -qF -- '--config -' "$tmp/bin/argv.log" || fail "curl does not read its URL from stdin"
grep -qE 'curl[^|]*api\.telegram\.org' "$tmp/bin/argv.log" && fail "Telegram URL (with the token) in curl argv"
grep -q host-secret-777 "$tmp/bin/argv.log" && fail "host expanded the token into argv"

# Case 3: Telegram rejects the token -> exit 1.
if out="$(run env STUB_TOKEN=set STUB_GETME="FAIL Telegram said: Unauthorized" STUB_GETME_RC=1)"; then
  fail "rejected token should fail"
fi
[[ "$out" == *Unauthorized* ]] || fail "reason not shown: $out"

# Case 4: Hermes not running -> exit 1 with a hint, not "skipped".
if out="$(run env STUB_TOKEN=down)"; then fail "stack down should fail"; fi
[[ "$out" != *skipped* ]] || fail "stack down reported as skipped"
[[ "$out" == *"make up"* ]] || fail "no 'make up' hint: $out"

echo "PASS: telegram_check.sh"
