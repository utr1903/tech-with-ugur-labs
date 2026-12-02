#!/usr/bin/env bash
# Tests isolation.sh with stub `docker` and `ipconfig` commands on PATH.
# The host listener is real (python3 -m http.server); everything Docker
# says is scripted, so each way the proof can break is tried once.
set -euo pipefail

lab="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

mkdir -p "$tmp/lab/scripts" "$tmp/bin"
cp "$lab/scripts/isolation.sh" "$tmp/lab/scripts/isolation.sh"

# Stub docker. Knobs (all optional):
#   STUB_AGENT_GW      gateway of the agent network (default 192.0.2.1, a
#                      documentation address the host cannot reach; 127.0.0.1
#                      plays Linux, where the host owns that address)
#   STUB_AGENT_GW_LEAK the probe reaches the agent-network gateway
#   STUB_CONTROL_FAIL  hosts the control container cannot reach
#   STUB_LEAK          probe check id reported as leaking (ok=false)
#   STUB_CONNECTED     host check id that connected, in the probe's words
#   STUB_WRONG_TARGET  probe check id reporting some other host:port
#   STUB_DROP          probe check id missing from the output
#   STUB_HARNESS_RC    exit code of `harness isolation-agent`
#   STUB_INSPECT       good | two_mounts | socket | port | network | writable
cat >"$tmp/bin/docker" <<'STUB'
#!/usr/bin/env bash
dir="$(dirname "$0")"
printf '%s\n' "$*" >>"$dir/argv.log"
args=" $* "
envval() { local v; v="$(printf '%s\n' "$@" | sed -n "s/^$1=//p" | head -1)"; printf '%s' "$v"; }
case "$args" in
  *" network inspect "*_agent*) echo "${STUB_AGENT_GW:-192.0.2.1}" ;;
  *" network inspect "*_outside*) echo "172.21.0.1" ;;
  *" --entrypoint getent "*) echo "192.168.65.254  STREAM host.docker.internal" ;;
  *" run --rm --network "*curlimages*)
    url="${*: -1}"; host="${url#http://}"; host="${host%%:*}"
    for bad in $STUB_CONTROL_FAIL; do [[ "$host" == "$bad" ]] && exit 7; done
    exit 0 ;;
  *" compose exec "*probe.sh*)
    port="" gw="" lan="" tip=""
    for a in "$@"; do
      case "$a" in
        PROBE_PORT=*) port="${a#*=}" ;; GATEWAY_IP=*) gw="${a#*=}" ;;
        LAN_IP=*) lan="${a#*=}" ;; TELEGRAM_IP=*) tip="${a#*=}" ;;
      esac
    done
    line() {
      local id="$1" detail="$2" ok=true
      [[ "$id" == "$STUB_DROP" ]] && return
      [[ "$id" == "$STUB_LEAK" ]] && ok=false
      [[ "$id" == docker_gateway_unreachable && -n "${STUB_AGENT_GW_LEAK:-}" && "$gw" == "${STUB_AGENT_GW:-}" ]] && ok=false
      [[ "$id" == "$STUB_WRONG_TARGET" ]] && detail="10.9.9.9:1 not reachable (timed out)"
      if [[ "$id" == "${STUB_CONNECTED:-}" ]]; then
        ok=false detail="${detail%% *} connected: the sandbox can reach it"
      fi
      printf '{"check": "%s", "ok": %s, "detail": "%s"}\n' "$id" "$ok" "$detail"
    }
    line no_docker_socket "no docker.sock"
    line no_host_share_mounts "only Docker's own mounts"
    line host_gateway_unreachable "host.docker.internal:$port not reachable (unresolvable)"
    line docker_gateway_unreachable "$gw:$port not reachable (timed out)"
    if [[ -n "$lan" ]]; then line lan_unreachable "$lan:$port not reachable (timed out)"
    else echo '{"check": "lan_unreachable", "ok": null, "detail": "skipped: LAN_IP not set"}'; fi
    line proxy_denies_ip_literal "${tip:-1.1.1.1}:443 refused by the proxy"
    for id in metadata_unreachable direct_internet_unreachable proxy_denies_other \
      proxy_allows_bedrock proxy_allows_telegram; do line "$id" "fine"; done
    echo '{"check": "public_dns_resolves", "ok": null, "detail": "example.com resolves"}' ;;
  *" compose run "*harness*) echo "harness says hi"; exit "${STUB_HARNESS_RC:-0}" ;;
  *" compose ps -q hermes "*) echo "c0ffee" ;;
  *" inspect c0ffee "*)
    mounts='[{"Type":"volume","Destination":"/opt/data","Source":"/var/lib/docker/volumes/x/_data"}]'
    ports='{}' nets='{"hermes-tg-sandbox_agent":{}}' ro=true
    case "${STUB_INSPECT:-good}" in
      two_mounts) mounts='[{"Type":"volume","Destination":"/opt/data","Source":"v"},{"Type":"bind","Destination":"/work","Source":"/Users/x"}]' ;;
      socket) mounts='[{"Type":"bind","Destination":"/opt/data","Source":"/var/run/docker.sock"}]' ;;
      port) ports='{"8642/tcp":[{"HostIp":"","HostPort":"8642"}]}' ;;
      network) nets='{"hermes-tg-sandbox_agent":{},"hermes-tg-sandbox_outside":{}}' ;;
      writable) ro=false ;;
    esac
    printf '[{"Config":{"Env":["AWS_BEARER_TOKEN_BEDROCK=FAKE-INSPECT-SECRET"]},"Mounts":%s,"HostConfig":{"PortBindings":%s,"ReadonlyRootfs":%s},"NetworkSettings":{"Networks":%s}}]\n' \
      "$mounts" "$ports" "$ro" "$nets" ;;
  *) echo "stub docker: unexpected: $*" >&2; exit 99 ;;
esac
STUB
# The LAN address comes from the default-route interface (en7 here, not en0).
cat >"$tmp/bin/route" <<'STUB'
#!/usr/bin/env bash
[[ -n "${STUB_NO_LAN:-}" ]] && exit 1
printf '   route to: default\n  interface: en7\n'
STUB
cat >"$tmp/bin/ipconfig" <<'STUB'
#!/usr/bin/env bash
[[ "$*" == "getifaddr en7" ]] || exit 1
echo 192.168.1.50
STUB
cat >"$tmp/bin/ip" <<'STUB'
#!/usr/bin/env bash
[[ -n "${STUB_NO_LAN:-}" ]] && exit 1
echo "1.1.1.1 via 10.0.0.1 dev eth0 src 192.168.1.50 uid 1000"
STUB
chmod +x "$tmp/bin/docker" "$tmp/bin/route" "$tmp/bin/ipconfig" "$tmp/bin/ip"

fail() { echo "FAIL: $1" >&2; exit 1; }
# run [VAR=value...]: runs isolation.sh with the given stub knobs.
run() {
  rm -f "$tmp/bin/argv.log"
  # TELEGRAM_HOST=localhost: the host-side lookup works offline (127.0.0.1).
  (cd "$tmp/lab" && env PATH="$tmp/bin:$PATH" STUB_CONTROL_FAIL="" STUB_LEAK="" \
    STUB_WRONG_TARGET="" STUB_DROP="" TELEGRAM_HOST=localhost "$@" ./scripts/isolation.sh 2>&1)
}
expect_fail() {
  local why="$1" want="$2"; shift 2
  if out="$(run "$@")"; then fail "$why: should exit 1"; fi
  [[ "$out" == *"$want"* ]] || fail "$why: expected '$want' in output: $out"
}

# Case 1: everything holds -> exit 0; gateway from the network, LAN probed,
# harness got the same inputs, inspect output (with its env) never printed.
out="$(run)" || fail "happy path should pass: $out"
[[ "$out" == *"PASS  docker_gateway_unreachable"* ]] || fail "no gateway PASS: $out"
[[ "$out" == *"PASS  lan_unreachable"* ]] || fail "no LAN PASS: $out"
[[ "$out" != *FAIL* ]] || fail "unexpected FAIL: $out"
[[ "$out" != *FAKE-INSPECT-SECRET* ]] || fail "docker inspect env leaked into output"
grep -q -- "harness isolation-agent --probe-port [0-9]* --gateway-ip 172.21.0.1 --lan-ip 192.168.1.50 --telegram-ip 127.0.0.1" \
  "$tmp/bin/argv.log" || fail "harness not called with the probe inputs"
grep -q -- "-e TELEGRAM_IP=127.0.0.1 hermes" "$tmp/bin/argv.log" || fail "probe not given the Telegram address"
[[ "$out" == *"PASS  proxy_denies_ip_literal (127.0.0.1:443 "* ]] || fail "no bare-IP PASS for the Telegram address: $out"
grep -q -- "--network hermes-tg-sandbox_outside" "$tmp/bin/argv.log" || fail "control not on the outside network"

# The agent network's gateway is a host address on Linux only. Here the host
# cannot reach it (Docker Desktop), so it is skipped, never probed.
[[ "$out" == *"SKIP  agent-network gateway (not reachable from the host on this Docker setup)"* ]] \
  || fail "no agent-gateway SKIP: $out"
grep -q -- "-e GATEWAY_IP=192.0.2.1" "$tmp/bin/argv.log" && fail "unreachable agent gateway was probed"

# Case 1b: the host owns the agent gateway (Linux) -> a second probe run
# must show it unreachable from Hermes.
out="$(run STUB_AGENT_GW=127.0.0.1)" || fail "agent gateway held, should pass: $out"
grep -q -- "-e GATEWAY_IP=127.0.0.1" "$tmp/bin/argv.log" || fail "agent gateway not probed"
[[ "$out" == *"PASS  agent_gateway_unreachable (127.0.0.1:"* ]] || fail "no agent-gateway PASS: $out"
expect_fail "agent gateway leak" "FAIL  agent_gateway_unreachable" STUB_AGENT_GW=127.0.0.1 STUB_AGENT_GW_LEAK=1

# Case 2: network gateway not reachable from the control (Docker Desktop)
# -> falls back to the host gateway address and still passes.
out="$(run STUB_CONTROL_FAIL=172.21.0.1)" || fail "gateway fallback should pass: $out"
grep -q -- "--gateway-ip 192.168.65.254" "$tmp/bin/argv.log" || fail "no fallback to the host gateway"
[[ "$out" == *"host-gateway address"* ]] || fail "no note on what the gateway means here: $out"

# Case 3: no LAN address -> LAN check skipped, still passes.
out="$(run STUB_NO_LAN=1)" || fail "no LAN should pass: $out"
grep -q -- "--lan-ip" "$tmp/bin/argv.log" && fail "--lan-ip passed without a LAN address"

# Case 3b: api.telegram.org does not resolve on the host -> the probe falls
# back to its default IP; said so, still passes.
out="$(run TELEGRAM_HOST=nonexistent.invalid)" || fail "no Telegram address should pass: $out"
grep -q -- "TELEGRAM_IP" "$tmp/bin/argv.log" && fail "TELEGRAM_IP passed without an address"
grep -q -- "--telegram-ip" "$tmp/bin/argv.log" && fail "--telegram-ip passed without an address"
[[ "$out" == *"NOTE  could not resolve nonexistent.invalid"* ]] || fail "no note on the fallback: $out"

# Cases 4-6: the control cannot reach a target -> the test is invalid.
expect_fail "control misses host" "test invalid" STUB_CONTROL_FAIL=host.docker.internal
expect_fail "control misses LAN" "test invalid" STUB_CONTROL_FAIL=192.168.1.50
expect_fail "control misses both gateways" "test invalid" STUB_CONTROL_FAIL="172.21.0.1 192.168.65.254"

# Cases 7-9: the probe reports a leak, another target, or a missing check.
expect_fail "leak" "FAIL  metadata_unreachable" STUB_LEAK=metadata_unreachable
expect_fail "wrong target" "FAIL  docker_gateway_unreachable" STUB_WRONG_TARGET=docker_gateway_unreachable
expect_fail "bare-IP check on another IP" "FAIL  proxy_denies_ip_literal" STUB_WRONG_TARGET=proxy_denies_ip_literal
expect_fail "missing check" "FAIL  proxy_allows_telegram" STUB_DROP=proxy_allows_telegram

# Case 9b: a host check connected -> reported as a leak of that target,
# not as a probe that ran with other inputs.
expect_fail "host leak" "FAIL  lan_unreachable (192.168.1.50:" STUB_CONNECTED=lan_unreachable
[[ "$out" == *"connected: the sandbox can reach it"* ]] || fail "leak reason not shown: $out"
[[ "$out" != *"probe tested something else"* ]] || fail "leak reported as other inputs: $out"

# Case 10: the agent-driven run fails.
expect_fail "harness" "FAIL  harness isolation-agent" STUB_HARNESS_RC=1

# Cases 11-15: the container is configured with a way out.
expect_fail "extra mount" "FAIL  mounts" STUB_INSPECT=two_mounts
expect_fail "docker socket" "FAIL  no docker.sock" STUB_INSPECT=socket
expect_fail "published port" "FAIL  no published ports" STUB_INSPECT=port
expect_fail "second network" "FAIL  networks" STUB_INSPECT=network
expect_fail "writable root" "FAIL  read-only root" STUB_INSPECT=writable

echo "PASS: isolation.sh"
