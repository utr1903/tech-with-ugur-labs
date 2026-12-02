#!/usr/bin/env bash
# Proves the Bedrock key is dead after `terraform destroy`: the same
# Converse call that worked before must now be refused as an unknown
# credential (HTTP 401/403). A 403 AccessDeniedException does NOT count:
# it means AWS still recognised the key and only denied this call.
# Revocation can take a few seconds to spread, so it asks up to 12 times,
# 5 seconds apart. Once refused, the key line in .env is blanked.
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
trap 'rm -f "$headers"' EXIT

# converse: one Converse call with the key from .env. Prints
# "<HTTP status> <error type>", the type from the x-amzn-ErrorType header
# without its URL suffix ("-" if there is none).
converse() {
  local status type
  : >"$headers"
  status="$(dotenv header | curl --silent --output /dev/null --max-time 20 \
    --dump-header "$headers" --write-out '%{http_code}' --header @- \
    --header 'Content-Type: application/json' --data "$body" "$url" || true)"
  type="$(tr -d '\r' <"$headers" | awk -F': *' 'tolower($1) == "x-amzn-errortype" {print $2}' \
    | cut -d: -f1 | tail -1)"
  echo "${status:-000} ${type:--}"
}

answer=""
for ((try = 1; try <= tries; try++)); do
  answer="$(converse)"
  status="${answer%% *}"
  type="${answer#* }"
  if [[ ("$status" == 401 || "$status" == 403) && "$type" != AccessDeniedException ]]; then
    if dotenv blank AWS_BEARER_TOKEN_BEDROCK; then
      echo "PASS  key revoked: Bedrock refused it with HTTP $status $type (try $try); key line in .env blanked"
      exit 0
    fi
    echo "FAIL  key revoked (HTTP $status $type), but no key line in .env could be blanked." >&2
    exit 1
  fi
  echo "      try $try/$tries: HTTP $status $type: the key is still recognised or the check failed"
  if ((try < tries)); then sleep "$wait_seconds"; fi
done

echo "FAIL  key NOT revoked: last answer HTTP $answer after $tries tries." >&2
echo "      Delete the IAM user's service-specific credential by hand (AWS console > IAM)." >&2
exit 1
