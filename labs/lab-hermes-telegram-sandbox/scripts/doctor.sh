#!/usr/bin/env bash
# Checks that the tools and AWS access the lab needs are in place.
set -uo pipefail

lab="$(cd "$(dirname "$0")/.." && pwd)"
failed=0

check() {
  local label="$1"
  shift
  if "$@" >/dev/null 2>&1; then
    echo "✓ $label"
  else
    echo "✗ $label"
    failed=1
  fi
}

region="${BEDROCK_REGION:-us-east-1}"
model="${BEDROCK_MODEL_ID:-zai.glm-4.7}"

check "docker is running" docker info
check "docker compose is available" docker compose version
check "terraform is installed" terraform version
check "aws cli is installed" aws --version
check "jq is installed (isolation proof)" jq --version
check "shellcheck is installed (make test)" shellcheck --version
check "aws credentials work (sts get-caller-identity)" aws sts get-caller-identity
check "model $model is available in $region" \
  aws bedrock get-foundation-model --model-identifier "$model" --region "$region"

cd "$lab" || exit 1
exit "$failed"
