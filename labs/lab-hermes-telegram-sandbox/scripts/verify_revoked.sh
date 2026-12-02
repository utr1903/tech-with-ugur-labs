#!/usr/bin/env bash
# Proves the Bedrock key is dead after `terraform destroy`: the same
# Converse call that worked before must now be refused (HTTP 403).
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
    out = [args[0] + "=" if line.split("=", 1)[0] == args[0] else line for line in lines]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    os.chmod(path, 0o600)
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

# converse_status: HTTP status of one Converse call with the key from .env.
converse_status() {
  dotenv header | curl --silent --output /dev/null --max-time 20 \
    --write-out '%{http_code}' --header @- \
    --header 'Content-Type: application/json' --data "$body" "$url" || true
}

status=""
for ((try = 1; try <= tries; try++)); do
  status="$(converse_status)"
  if [[ "$status" == 403 ]]; then
    dotenv blank AWS_BEARER_TOKEN_BEDROCK
    echo "PASS  key revoked: Bedrock refused it with HTTP 403 (try $try); key line in .env blanked"
    exit 0
  fi
  echo "      try $try/$tries: HTTP $status, the key is still accepted or the check failed"
  if ((try < tries)); then sleep "$wait_seconds"; fi
done

echo "FAIL  key NOT revoked: last answer HTTP $status after $tries tries." >&2
echo "      Delete the IAM user's service-specific credential by hand (AWS console > IAM)." >&2
exit 1
