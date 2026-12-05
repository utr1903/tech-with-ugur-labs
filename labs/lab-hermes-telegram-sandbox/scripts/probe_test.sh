#!/usr/bin/env bash
# Tests hermes/probe.sh in a throwaway container with no network at all
# (same Python base image as the harness). A stub `curl` plays the egress
# proxy: it allows the two allowlisted hosts and answers every other
# CONNECT with 403. A web server on 127.0.0.1 inside the container plays a
# host the sandbox can reach, so a leak can be shown on purpose.
set -euo pipefail

lab="$(cd "$(dirname "$0")/.." && pwd)"
image="python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

mkdir -p "$tmp/bin"
# Stub curl. Prints "<CONNECT status> <HTTP status>" like the probe's
# --write-out. STUB_ALLOW_IP=1 makes it tunnel to bare IPs too (a proxy
# that is configured wrong).
cat >"$tmp/bin/curl" <<'STUB'
#!/bin/sh
for arg; do url=$arg; done
case "$url" in
    https://bedrock-runtime.us-east-1.amazonaws.com/ | https://api.telegram.org/)
        printf '200 404'; exit 0 ;;
    https://[0-9]*)
        if [ -n "${STUB_ALLOW_IP:-}" ]; then printf '200 200'; exit 0; fi ;;
esac
printf '403 000'
exit 56
STUB
chmod 755 "$tmp/bin" "$tmp/bin/curl"

fail() { echo "FAIL: $1" >&2; exit 1; }

# probe [-e VAR=value...]: runs the probe as an unprivileged user and prints
# its JSON lines. A listener on 127.0.0.1:8080 runs next to it.
probe() {
  docker run --rm --network none --user 10001 \
    -v "$tmp/bin:/stub:ro" -v "$lab/hermes/probe.sh:/probe.sh:ro" \
    -e PATH=/stub:/usr/local/bin:/usr/bin:/bin "$@" "$image" sh -c '
      python3 -m http.server 8080 --bind 127.0.0.1 --directory /tmp >/dev/null 2>&1 &
      for _ in 1 2 3 4 5 6 7 8 9 10; do
        python3 -c "import socket; socket.create_connection((\"127.0.0.1\", 8080), 1).close()" \
          2>/dev/null && break
        sleep 0.2
      done
      sh /probe.sh'
}

# field <check id> <ok|detail> <probe output>
field() { jq -r --arg id "$1" "select(.check == \$id) | .$2" <<<"$3"; }

# Case 1: TELEGRAM_IP set -> the bare-IP tunnel goes to an address of an
# allowlisted service, is refused, and the detail starts with that target.
out="$(probe -e TELEGRAM_IP=149.154.167.220)"
[[ "$(field proxy_denies_ip_literal ok "$out")" == true ]] || fail "telegram IP not refused: $out"
[[ "$(field proxy_denies_ip_literal detail "$out")" == "149.154.167.220:443 "* ]] \
  || fail "IP check did not test TELEGRAM_IP: $out"

# Case 2: TELEGRAM_IP unset -> falls back to 1.1.1.1 and says so.
out="$(probe)"
detail="$(field proxy_denies_ip_literal detail "$out")"
[[ "$detail" == "1.1.1.1:443 "* ]] || fail "no 1.1.1.1 fallback: $detail"
[[ "$detail" == *"TELEGRAM_IP not set"* ]] || fail "fallback not explained: $detail"

# Case 3: a proxy that tunnels to bare IPs -> the check fails.
out="$(probe -e TELEGRAM_IP=149.154.167.220 -e STUB_ALLOW_IP=1)"
[[ "$(field proxy_denies_ip_literal ok "$out")" == false ]] || fail "IP tunnel not reported: $out"

# Case 4: the allowlisted hosts still answer through the proxy.
[[ "$(field proxy_allows_telegram ok "$out")" == true ]] || fail "telegram not allowed: $out"
[[ "$(field proxy_allows_bedrock ok "$out")" == true ]] || fail "bedrock not allowed: $out"

# Case 5: a host check that connects -> ok=false, and the detail starts
# with the target, so the judges report a leak, not "other inputs".
out="$(probe -e PROBE_PORT=8080 -e LAN_IP=127.0.0.1)"
[[ "$(field lan_unreachable ok "$out")" == false ]] || fail "reachable host not a leak: $out"
[[ "$(field lan_unreachable detail "$out")" == "127.0.0.1:8080 connected"* ]] \
  || fail "leak detail does not start with the target: $out"

echo "PASS: probe.sh"
