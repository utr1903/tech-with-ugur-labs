#!/usr/bin/env bash
# The whole proof, one step after another, against the running stack
# (`make up` first). A failed step does not stop the run: every step runs,
# then a summary lists what failed and the script exits 1.
#
#   check       the stack is healthy, on the right model, with its MCP tools
#   scope       the Bedrock key reaches this model and no other
#   agent       the agent searches the web and reads a page via the MCP server
#   coding      the agent writes and runs code in its terminal
#   isolation   a real host listener the agent cannot reach, and the
#               container's mounts, ports and networks
#   ssrf        the page reader refuses internal addresses
#   egress-log  the proxy only ever let traffic out to the allowlist
set -euo pipefail

cd "$(dirname "$0")/.."

passed=()
failed=()

# step <name> <command...>
step() {
  local name="$1"
  shift
  echo
  echo "=== $name"
  if "$@"; then
    echo "PASS $name"
    passed+=("$name")
  else
    echo "FAIL $name"
    failed+=("$name")
  fi
}

# The harness joins the running stack; --no-deps leaves the services alone.
harness() { docker compose run --rm --build --no-deps harness "$@"; }

step check harness check
step scope harness scope
step agent harness agent
step coding harness coding
step isolation ./scripts/isolation.sh
step ssrf harness ssrf
step egress-log harness egress-log

echo
if ((${#failed[@]})); then
  echo "e2e: ${#passed[@]} passed, ${#failed[@]} failed: ${failed[*]}"
  exit 1
fi
echo "e2e: ${#passed[@]} passed, 0 failed"
