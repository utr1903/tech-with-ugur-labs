#!/usr/bin/env bash
# Tests verify_revoked.sh in a temp copy of the lab, with a stub `curl`
# on PATH that answers with scripted HTTP codes. No real key is involved.
set -euo pipefail

lab="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

mkdir -p "$tmp/lab/scripts" "$tmp/bin"
cp "$lab/scripts/verify_revoked.sh" "$tmp/lab/scripts/verify_revoked.sh"

# Stub curl: records its argv and stdin, then answers with the next entry of
# STUB_CODES (space separated; the last one repeats). An entry is
# `<status>[:<x-amzn-ErrorType>[:<body>]]`, body `auth` or `policy`: the
# status goes to stdout like `-w %{http_code}`, the error type into the
# --dump-header file, the body into the --output file. The `auth` answer is
# what Bedrock really sent for a deleted key; `policy` is what a live key
# gets for a model its policy does not allow (with a made-up account id).
cat >"$tmp/bin/curl" <<'STUB'
#!/usr/bin/env bash
dir="$(dirname "$0")"
printf '%s\n' "$*" >>"$dir/argv.log"
cat >>"$dir/stdin.log"
headers="" output=""
while (($#)); do
  [[ "$1" == --dump-header ]] && headers="$2"
  [[ "$1" == --output ]] && output="$2"
  shift
done
n="$(wc -l <"$dir/argv.log" | tr -d ' ')"
read -r -a codes <<<"$STUB_CODES"
i=$((n - 1)); (( i < ${#codes[@]} )) || i=$((${#codes[@]} - 1))
IFS=: read -r status type body <<<"${codes[$i]}"
{
  printf 'HTTP/1.1 %s\r\n' "$status"
  [[ -n "$type" ]] && printf 'x-amzn-ErrorType: %s:http://internal.amazon.com/coral/com.amazon.coral.service/\r\n' "$type"
  printf '\r\n'
} >"$headers"
case "$body" in
  auth) printf '%s' '{"Message":"Authentication failed: Please make sure your API Key is valid."}' ;;
  policy) printf '%s' '{"message":"User: arn:aws:iam::111122223333:user/x is not authorized to perform: bedrock:InvokeModel on resource: y"}' ;;
  *) : ;;
esac >"$output"
printf '%s' "$status"
STUB
chmod +x "$tmp/bin/curl"

key=FAKE-BEDROCK-SECRET-123
fail() { echo "FAIL: $1" >&2; exit 1; }
write_env() {
  printf '%s\n' "# comment" "AWS_BEARER_TOKEN_BEDROCK=$1" "BEDROCK_REGION=us-east-1" \
    "BEDROCK_MODEL_ID=zai.glm-4.7" "API_SERVER_KEY=keep-me" >"$tmp/lab/.env"
  chmod 600 "$tmp/lab/.env"
  rm -f "$tmp/bin/argv.log" "$tmp/bin/stdin.log"
}
run() { (cd "$tmp/lab" && PATH="$tmp/bin:$PATH" REVOKE_WAIT_SECONDS=0 STUB_CODES="$1" ./scripts/verify_revoked.sh 2>&1); }
val() { grep "^$1=" "$tmp/lab/.env" | cut -d= -f2-; }
calls() { wc -l <"$tmp/bin/argv.log" | tr -d ' '; }
mode() { stat -f %Lp "$1" 2>/dev/null || stat -c %a "$1"; }

# What Bedrock answered for a deleted key, seen on a real `make destroy`.
revoked=403:AccessDeniedException:auth

# Case 1: authentication failed at once -> PASS, error type and a fixed
# label shown (never the body), key line blanked, mode kept, others kept.
write_env "$key"
out="$(run "$revoked")" || fail "revoked key should pass: $out"
[[ "$out" == *PASS* ]] || fail "no PASS in output"
[[ "$out" == *"AccessDeniedException (authentication failed)"* ]] || fail "type and label not shown: $out"
[[ "$out" != *"Please make sure"* ]] || fail "response body printed: $out"
[[ "$out" != *"$key"* ]] || fail "output leaks the key"
grep -q "$key" "$tmp/bin/argv.log" && fail "key passed in curl argv"
grep -q "Authorization: Bearer $key" "$tmp/bin/stdin.log" || fail "header not sent on stdin"
grep -q "bedrock-runtime.us-east-1.amazonaws.com/model/zai.glm-4.7/converse" "$tmp/bin/argv.log" || fail "wrong URL"
[[ -z "$(val AWS_BEARER_TOKEN_BEDROCK)" ]] || fail "key line not blanked"
grep -q '^AWS_BEARER_TOKEN_BEDROCK=$' "$tmp/lab/.env" || fail "key line removed instead of blanked"
[[ "$(val API_SERVER_KEY)" == keep-me ]] || fail "other lines changed"
[[ "$(mode "$tmp/lab/.env")" == 600 ]] || fail "mode is not 600"

# Case 2: the key keeps working -> FAIL after 12 tries, key kept.
write_env "$key"
if out="$(run 200)"; then fail "200 should fail"; fi
[[ "$out" == *FAIL* ]] || fail "no FAIL in output"
[[ "$out" != *"$key"* ]] || fail "output leaks the key on failure"
[[ "$(calls)" == 12 ]] || fail "expected 12 tries, got $(calls)"
[[ "$(val AWS_BEARER_TOKEN_BEDROCK)" == "$key" ]] || fail "key blanked although still live"

# Case 2b: denied by policy means the key still authenticates (only this
# call is not allowed) -> not revoked: retry, then FAIL. The body holds an
# account id and is never printed.
write_env "$key"
if out="$(run 403:AccessDeniedException:policy)"; then fail "policy denial should fail"; fi
[[ "$out" == *"AccessDeniedException (denied by policy)"* ]] || fail "type and label not shown: $out"
[[ "$out" != *111122223333* ]] || fail "response body printed: $out"
[[ "$(calls)" == 12 ]] || fail "expected 12 tries, got $(calls)"
[[ "$(val AWS_BEARER_TOKEN_BEDROCK)" == "$key" ]] || fail "key blanked although it authenticates"

# Case 2c: 401/403 with no error type and no recognisable message proves
# nothing -> retry, then FAIL as inconclusive.
for bare in 403 401; do
  write_env "$key"
  if out="$(run "$bare")"; then fail "bare $bare should fail"; fi
  [[ "$out" == *inconclusive* ]] || fail "bare $bare not called inconclusive: $out"
  [[ "$(calls)" == 12 ]] || fail "expected 12 tries, got $(calls)"
  [[ "$(val AWS_BEARER_TOKEN_BEDROCK)" == "$key" ]] || fail "key blanked after bare $bare"
done

# Case 3: revocation takes a moment -> PASS on the third try.
write_env "$key"
out="$(run "200 200 $revoked")" || fail "200,200,revoked should pass: $out"
[[ "$(calls)" == 3 ]] || fail "expected 3 tries, got $(calls)"
[[ -z "$(val AWS_BEARER_TOKEN_BEDROCK)" ]] || fail "key not blanked after late 403"

# Case 3b: an invalid-credential error type counts without a message.
for type in UnrecognizedClientException InvalidSignatureException ExpiredTokenException; do
  write_env "$key"
  out="$(run "403:$type")" || fail "$type should pass: $out"
  [[ "$out" == *"$type"* ]] || fail "$type not shown: $out"
  [[ -z "$(val AWS_BEARER_TOKEN_BEDROCK)" ]] || fail "key not blanked after $type"
done

# Case 3c: 401 with the authentication-failed message counts too.
write_env "$key"
out="$(run 401::auth)" || fail "401 with authentication failed should pass: $out"
[[ -z "$(val AWS_BEARER_TOKEN_BEDROCK)" ]] || fail "key not blanked after 401"

# Case 3d: spaces around the key name: found by the check, so blanked too.
write_env "$key"
sed -i.bak "s/^AWS_BEARER_TOKEN_BEDROCK=.*/ AWS_BEARER_TOKEN_BEDROCK = $key/" "$tmp/lab/.env"
out="$(run "$revoked")" || fail "spaced key line should pass: $out"
grep -q "$key" "$tmp/lab/.env" && fail "spaced key line not blanked"
[[ "$out" == *blanked* ]] || fail "no 'blanked' in output: $out"

# Case 4: no key in .env -> message, exit 0, no call.
write_env ""
out="$(run "$revoked")" || fail "blank key should exit 0"
[[ "$out" == *"no Bedrock key"* ]] || fail "no message for blank key: $out"
[[ ! -f "$tmp/bin/argv.log" ]] || fail "curl called without a key"

# Case 5: no .env at all -> message, exit 0.
rm -f "$tmp/lab/.env"
out="$(run "$revoked")" || fail "missing .env should exit 0"
[[ "$out" == *"no Bedrock key"* ]] || fail "no message for missing .env: $out"

echo "PASS: verify_revoked.sh"
