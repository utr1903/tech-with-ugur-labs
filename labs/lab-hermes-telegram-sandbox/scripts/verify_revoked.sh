#!/usr/bin/env bash
# Proves the Bedrock key is dead after `terraform destroy`: the same
# Converse call that worked before must now fail authentication. PASS needs
# HTTP 401/403 AND either the message "Authentication failed" (what Bedrock
# says for a deleted API key, as a 403 AccessDeniedException) or an
# invalid-credential error type. A 403 whose message says "not authorized
# to perform" means the key still works and only this call was denied by
# policy; a 401/403 with neither proves nothing. Both are retried, then
# fail. Revocation takes a few seconds to spread (the first try may still
# succeed), so it asks up to 12 times, 5 seconds apart. Once refused, the
# key line in .env is blanked.
#
# The response body is never printed: it can contain the AWS account id.
# Only the error type and a fixed label are shown.
#
# The key never enters a shell variable, the process list or the output:
# Python reads it from .env and pipes the Authorization header straight
# into curl's stdin (`-H @-`).
set -euo pipefail

lab="$(cd "$(dirname "$0")/.." && pwd)"
env_file="$lab/.env"
tries=12
wait_seconds="${REVOKE_WAIT_SECONDS:-5}"

# dotenv <get NAME DEFAULT | has NAME | header | blank NAME>
# Small .env helper. `header` prints the Authorization header line;
# `get` is only used for the non-secret region and model ID.
dotenv() {
  ENV_FILE="$env_file" python3 -I -c '
import os, sys

path = os.environ["ENV_FILE"]
mode, args = sys.argv[1], sys.argv[2:]
try:
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
except FileNotFoundError:
    lines = []
values = {}
for line in lines:
    if "=" in line and not line.startswith("#"):
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()

if mode == "get":
    print(values.get(args[0]) or args[1])
elif mode == "has":
    sys.exit(0 if values.get(args[0]) else 1)
elif mode == "header":
    print("Authorization: Bearer " + values["AWS_BEARER_TOKEN_BEDROCK"])
elif mode == "blank":
    # Same matching as above; exit 1 if no line had a value to blank.
    out, changed = [], False
    for line in lines:
        if "=" in line and not line.startswith("#") and line.split("=", 1)[0].strip() == args[0]:
            changed = changed or bool(line.split("=", 1)[1].strip())
            line = args[0] + "="
        out.append(line)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    os.chmod(path, 0o600)
    sys.exit(0 if changed else 1)
' "$@"
}

if ! dotenv has AWS_BEARER_TOKEN_BEDROCK; then
  echo "verify-revoked: no Bedrock key in .env, nothing to check."
  exit 0
fi

region="$(dotenv get BEDROCK_REGION us-east-1)"
model="$(dotenv get BEDROCK_MODEL_ID zai.glm-4.7)"
url="https://bedrock-runtime.${region}.amazonaws.com/model/${model}/converse"
body='{"messages":[{"role":"user","content":[{"text":"Say ok."}]}],"inferenceConfig":{"maxTokens":5}}'

headers="$(mktemp)"
response="$(mktemp)"
trap 'rm -f "$headers" "$response"' EXIT

# converse: one Converse call with the key from .env. Prints
# "<HTTP status> <error type> <label>": the type from the x-amzn-ErrorType
# header without its URL suffix ("-" if there is none), and a fixed label
# for the message in the body: "authentication failed", "denied by policy"
# or "other". The body itself stays in a temp file.
converse() {
  local status type label=other
  : >"$headers"
  : >"$response"
  status="$(dotenv header | curl --silent --output "$response" --max-time 20 \
    --dump-header "$headers" --write-out '%{http_code}' --header @- \
    --header 'Content-Type: application/json' --data "$body" "$url" || true)"
  type="$(tr -d '\r' <"$headers" | awk -F': *' 'tolower($1) == "x-amzn-errortype" {print $2}' \
    | cut -d: -f1 | tail -1)"
  if grep -qi 'authentication failed' "$response"; then
    label="authentication failed"
  elif grep -qi 'not authorized to perform' "$response"; then
    label="denied by policy"
  fi
  echo "${status:-000} ${type:--} $label"
}

# revoked <status> <type> <label>: exit 0 if the answer shows a dead key.
revoked() {
  [[ "$1" == 401 || "$1" == 403 ]] || return 1
  [[ "$3" == "authentication failed" ]] && return 0
  case "$2" in
    UnrecognizedClientException | InvalidSignatureException | ExpiredTokenException) return 0 ;;
  esac
  return 1
}

# why <status> <label>: what a not-revoked answer means, for the try line.
why() {
  if [[ "$1" != 401 && "$1" != 403 ]]; then
    echo "the key still works or the call failed"
  elif [[ "$2" == "denied by policy" ]]; then
    echo "the key still works, only this call was denied"
  else
    echo "inconclusive: refused, but not as an invalid key"
  fi
}

answer=""
for ((try = 1; try <= tries; try++)); do
  answer="$(converse)"
  read -r status type label <<<"$answer"
  shown="HTTP $status $type ($label)"
  if revoked "$status" "$type" "$label"; then
    if dotenv blank AWS_BEARER_TOKEN_BEDROCK; then
      echo "PASS  key revoked: Bedrock refused it with $shown (try $try); key line in .env blanked"
      exit 0
    fi
    echo "FAIL  key revoked ($shown), but no key line in .env could be blanked." >&2
    exit 1
  fi
  echo "      try $try/$tries: $shown: $(why "$status" "$label")"
  if ((try < tries)); then sleep "$wait_seconds"; fi
done

echo "FAIL  key NOT revoked: last answer $shown after $tries tries: $(why "$status" "$label")." >&2
echo "      Delete the IAM user's service-specific credential by hand (AWS console > IAM)." >&2
exit 1
