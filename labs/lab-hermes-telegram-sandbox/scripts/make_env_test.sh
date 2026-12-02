#!/usr/bin/env bash
# Tests make_env.sh in a temp copy of the lab, with a stub `terraform`
# on PATH that prints fake outputs. No real secrets are involved.
set -euo pipefail

lab="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

mkdir -p "$tmp/lab/scripts" "$tmp/bin"
cp "$lab/.env.example" "$tmp/lab/.env.example"
cp "$lab/scripts/make_env.sh" "$tmp/lab/scripts/make_env.sh"

# Stub terraform: answers `output -raw <name>` with fake values.
cat >"$tmp/bin/terraform" <<'STUB'
#!/usr/bin/env bash
[[ -z "${STUB_TF_FAIL:-}" ]] || { echo "No outputs found" >&2; exit 1; }
case "${*: -1}" in
  bedrock_api_key) printf 'FAKE-BEDROCK-SECRET-123' ;;
  bedrock_region) printf 'us-east-1' ;;
  bedrock_model_id) printf 'zai.glm-4.7' ;;
  *) exit 1 ;;
esac
STUB
chmod +x "$tmp/bin/terraform"

fail() { echo "FAIL: $1" >&2; exit 1; }
run() { (cd "$tmp/lab" && PATH="$tmp/bin:$PATH" "$@" ./scripts/make_env.sh); }
val() { grep "^$1=" "$tmp/lab/.env" | cut -d= -f2-; }

# Case 1: no Telegram vars in the environment.
out="$(run env -u TELEGRAM_BOT_TOKEN -u TELEGRAM_ALLOWED_USERS)"
[[ "$out" != *FAKE-BEDROCK-SECRET-123* ]] || fail "stdout leaks the key"
[[ "$(stat -f %Lp "$tmp/lab/.env" 2>/dev/null || stat -c %a "$tmp/lab/.env")" == 600 ]] || fail "mode is not 600"
[[ "$(val AWS_BEARER_TOKEN_BEDROCK)" == FAKE-BEDROCK-SECRET-123 ]] || fail "key not set"
[[ "$(val BEDROCK_MODEL_ID)" == zai.glm-4.7 ]] || fail "model not set"
[[ -n "$(val API_SERVER_KEY)" ]] || fail "API_SERVER_KEY empty"
[[ -n "$(val SEARXNG_SECRET)" ]] || fail "SEARXNG_SECRET empty"
[[ -z "$(val TELEGRAM_BOT_TOKEN)" ]] || fail "token should stay empty"

# Case 2: generated secrets are kept on re-run.
api_before="$(val API_SERVER_KEY)"
run env -u TELEGRAM_BOT_TOKEN -u TELEGRAM_ALLOWED_USERS >/dev/null
[[ "$(val API_SERVER_KEY)" == "$api_before" ]] || fail "API_SERVER_KEY regenerated"

# Case 3: Telegram values come from the environment; stdout stays clean.
out="$(run env TELEGRAM_BOT_TOKEN=fake-tg-token-999 TELEGRAM_ALLOWED_USERS=123,456)"
[[ "$(val TELEGRAM_BOT_TOKEN)" == fake-tg-token-999 ]] || fail "token not set"
[[ "$(val TELEGRAM_ALLOWED_USERS)" == 123,456 ]] || fail "ids not set"
[[ "$out" != *fake-tg-token-999* && "$out" != *123,456* ]] || fail "stdout leaks telegram values"

# Case 4: invalid ID is rejected without echoing it.
if out="$(run env TELEGRAM_ALLOWED_USERS=12ab34 2>&1)"; then fail "bad id accepted"; fi
[[ "$out" != *12ab34* ]] || fail "error echoes the bad id"

# Case 5: no Terraform state yet -> a hint to run `make deploy`.
rm -f "$tmp/lab/.env"
if out="$(run env STUB_TF_FAIL=1 2>&1)"; then fail "missing outputs accepted"; fi
[[ "$out" == *"make deploy"* ]] || fail "no 'make deploy' hint: $out"

echo "PASS: make_env.sh"
