#!/usr/bin/env bash
# Creates .env from .env.example (mode 600) and fills in secrets.
# Prints which keys were set, never their values.
set -euo pipefail
umask 077

lab="$(cd "$(dirname "$0")/.." && pwd)"
env_file="$lab/.env"

if [[ ! -f "$env_file" ]]; then
  cp "$lab/.env.example" "$env_file"
fi
chmod 600 "$env_file"

# Optional Telegram ID: digits and commas only. Never echo the value.
if [[ -n "${TELEGRAM_ALLOWED_USERS:-}" && ! "$TELEGRAM_ALLOWED_USERS" =~ ^[0-9,]+$ ]]; then
  echo "TELEGRAM_ALLOWED_USERS must contain only digits and commas." >&2
  exit 1
fi

# Values from Terraform. Captured in variables, passed to Python via
# the environment (never argv, so they stay out of the process list).
# No outputs means `terraform apply` has not run yet.
if ! BEDROCK_KEY="$(terraform -chdir="$lab/terraform" output -raw bedrock_api_key 2>/dev/null)"; then
  echo "No Terraform outputs found: run 'make deploy' first." >&2
  exit 1
fi
BEDROCK_REGION_OUT="$(terraform -chdir="$lab/terraform" output -raw bedrock_region)"
BEDROCK_MODEL_OUT="$(terraform -chdir="$lab/terraform" output -raw bedrock_model_id)"
GEN_API_SERVER_KEY="$(openssl rand -hex 24)"
GEN_SEARXNG_SECRET="$(openssl rand -hex 32)"
export BEDROCK_KEY BEDROCK_REGION_OUT BEDROCK_MODEL_OUT GEN_API_SERVER_KEY GEN_SEARXNG_SECRET
export ENV_FILE="$env_file"

python3 -I - <<'PY'
import os

path = os.environ["ENV_FILE"]
with open(path, encoding="utf-8") as fh:
    lines = fh.read().splitlines()

# key -> (value, only_when_empty)
wanted = {
    "AWS_BEARER_TOKEN_BEDROCK": (os.environ["BEDROCK_KEY"], False),
    "BEDROCK_REGION": (os.environ["BEDROCK_REGION_OUT"], False),
    "BEDROCK_MODEL_ID": (os.environ["BEDROCK_MODEL_OUT"], False),
    "API_SERVER_KEY": (os.environ["GEN_API_SERVER_KEY"], True),
    "SEARXNG_SECRET": (os.environ["GEN_SEARXNG_SECRET"], True),
}
for key in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_ALLOWED_USERS"):
    if os.environ.get(key):
        wanted[key] = (os.environ[key], False)

done = set()
out = []
for line in lines:
    key = line.split("=", 1)[0]
    if key in wanted and "=" in line and not line.startswith("#"):
        value, only_empty = wanted[key]
        current = line.split("=", 1)[1]
        if only_empty and current:
            out.append(line)
        else:
            out.append(f"{key}={value}")
            done.add(key)
    else:
        out.append(line)
for key, (value, only_empty) in wanted.items():
    if key not in done and not any(l.startswith(key + "=") for l in out):
        out.append(f"{key}={value}")
        done.add(key)

with open(path, "w", encoding="utf-8") as fh:
    fh.write("\n".join(out) + "\n")
print("set: " + ", ".join(sorted(done)) if done else "set: nothing")
PY
chmod 600 "$env_file"
