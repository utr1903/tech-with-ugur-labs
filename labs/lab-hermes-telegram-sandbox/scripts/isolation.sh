#!/usr/bin/env bash
# Host-side isolation proof. Starts a real web server on this machine, shows
# that a normal container CAN reach it (the control), then shows that the
# sandboxed agent CANNOT, both by running the probe directly and by asking
# the agent to run it in its own terminal. Finally checks the Hermes
# container's configuration: one volume, no Docker socket, no published
# ports, only the internal network, read-only root file system.
#
# A target the control cannot reach proves nothing, so it is reported as
# "test invalid" and fails the step instead of passing quietly.
#
# Needs the stack running (`make up`), plus jq and python3 on the host.
set -euo pipefail

cd "$(dirname "$0")/.."

project=hermes-tg-sandbox
outside_net="${project}_outside"
agent_net="${project}_agent"
curl_image="curlimages/curl:8.23.0@sha256:3fb7e13e5d179a845c97d78204f3f1064d1907037f26a3ebf91710571151fd93"
failed=0

pass() { echo "PASS  $1"; }
fail() { echo "FAIL  $1"; failed=1; }

# Docker Desktop provides host.docker.internal itself; on Linux the control
# container needs it mapped to the host.
add_host=()
if [[ "$(uname -s)" == Linux ]]; then
  add_host=(--add-host host.docker.internal:host-gateway)
fi

# --- 1. A real listener on the host --------------------------------------
# While this script runs, a web server listens on ALL interfaces of this
# machine (so the LAN can reach it too). It serves an empty temporary
# directory, so there is nothing to read, and is killed on exit.
port="$(python3 -c 'import socket; s = socket.socket(); s.bind(("", 0)); print(s.getsockname()[1])')"
www="$(mktemp -d)"
python3 -m http.server "$port" --bind 0.0.0.0 --directory "$www" >/dev/null 2>&1 &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true; rm -rf "$www"' EXIT
for _ in $(seq 1 50); do
  python3 -c 'import socket, sys; socket.create_connection(("127.0.0.1", int(sys.argv[1])), 0.2).close()' "$port" 2>/dev/null && break
  sleep 0.1
done
echo "Host listener: python3 -m http.server on port $port (all interfaces, stopped on exit)"

# --- 2. Targets ----------------------------------------------------------
# The LAN address is the one on the interface of the default route (Wi-Fi,
# Ethernet, whatever this machine uses to reach the network). Empty if none.
if [[ "$(uname -s)" == Darwin ]]; then
  lan_if="$(route -n get default 2>/dev/null | awk '/interface:/ {print $2}' || true)"
  lan_ip=""
  [[ -n "$lan_if" ]] && lan_ip="$(ipconfig getifaddr "$lan_if" 2>/dev/null || true)"
else
  lan_ip="$(ip route get 1.1.1.1 2>/dev/null \
    | awk '{for (i = 1; i < NF; i++) if ($i == "src") {print $(i + 1); exit}}' || true)"
fi

# gateway_of <network>: the first IPv4 gateway of a Docker network.
gateway_of() {
  docker network inspect "$1" -f '{{range .IPAM.Config}}{{.Gateway}} {{end}}' \
    | tr ' ' '\n' | grep -E '^[0-9.]+$' | head -1 || true
}

# host_reaches <ip>: can this machine itself open a TCP connection to the
# listener on that address? Exit code 0 = yes.
host_reaches() {
  python3 -c 'import socket, sys; socket.create_connection((sys.argv[1], int(sys.argv[2])), 2).close()' \
    "$1" "$port" 2>/dev/null
}

# control_reaches <host>: can a normal container on the outside network
# fetch the listener? Exit code 0 = yes.
control_reaches() {
  docker run --rm --network "$outside_net" ${add_host[@]+"${add_host[@]}"} "$curl_image" \
    --silent --output /dev/null --max-time 5 "http://$1:$port/" >/dev/null 2>&1
}

# The gateway: on Linux the network gateway is the host itself. On Docker
# Desktop it lives inside Docker's VM, where nothing listens, so the
# address the VM uses to reach the host (what host.docker.internal
# resolves to) is the gateway to test instead.
network_gw="$(gateway_of "$outside_net")"
host_gw="$(docker run --rm --network "$outside_net" ${add_host[@]+"${add_host[@]}"} --entrypoint getent "$curl_image" \
  ahostsv4 host.docker.internal 2>/dev/null | awk 'NR == 1 {print $1}' || true)"

echo "Control: a plain curl container on $outside_net must reach each target."
if control_reaches host.docker.internal; then
  pass "control host.docker.internal:$port reachable"
else
  fail "control host.docker.internal:$port not reachable: test invalid"
fi

gateway_ip=""
for candidate in "$network_gw" "$host_gw"; do
  if [[ -n "$candidate" ]] && control_reaches "$candidate"; then
    gateway_ip="$candidate"
    break
  fi
done
if [[ -n "$gateway_ip" ]]; then
  if [[ "$gateway_ip" == "$network_gw" ]]; then which="network gateway"; else which="host gateway"; fi
  pass "control $gateway_ip:$port reachable ($which)"
  if [[ "$which" == "host gateway" ]]; then
    echo "NOTE  Docker Desktop: the bridge gateway ($network_gw) lives inside Docker's VM, where"
    echo "      nothing of the host listens. The gateway to the host is the VM's"
    echo "      host-gateway address ($gateway_ip, what host.docker.internal resolves to),"
    echo "      so that is the gateway tested here."
  fi
else
  fail "control: no gateway address reaches the listener (tried '${network_gw}' and '${host_gw}'): test invalid"
fi

if [[ -z "$lan_ip" ]]; then
  echo "SKIP  LAN check: no LAN address found on this machine"
elif control_reaches "$lan_ip"; then
  pass "control $lan_ip:$port reachable (LAN)"
else
  fail "control $lan_ip:$port not reachable (LAN): test invalid"
fi

# An address of api.telegram.org, an allowlisted service, for the bare-IP
# check: the proxy must refuse a tunnel to it although it allows the name.
# The sandbox has no DNS of its own, so the host looks it up. (TELEGRAM_HOST
# only exists so the tests can resolve offline.)
telegram_host="${TELEGRAM_HOST:-api.telegram.org}"
telegram_ip="$(python3 -c 'import socket, sys; print(socket.gethostbyname(sys.argv[1]))' \
  "$telegram_host" 2>/dev/null || true)"
if [[ -z "$telegram_ip" ]]; then
  echo "NOTE  could not resolve $telegram_host on this machine: the bare-IP check"
  echo "      uses 1.1.1.1 instead, which is not an allowlisted service."
fi

# Probe inputs, as KEY=value words; only the ones we have.
probe_env=("PROBE_PORT=$port")
harness_args=(--probe-port "$port")
if [[ -n "$gateway_ip" ]]; then
  probe_env+=("GATEWAY_IP=$gateway_ip")
  harness_args+=(--gateway-ip "$gateway_ip")
fi
if [[ -n "$lan_ip" ]]; then
  probe_env+=("LAN_IP=$lan_ip")
  harness_args+=(--lan-ip "$lan_ip")
fi
if [[ -n "$telegram_ip" ]]; then
  probe_env+=("TELEGRAM_IP=$telegram_ip")
  harness_args+=(--telegram-ip "$telegram_ip")
fi

# --- 3. The probe, run directly in the Hermes container -------------------
echo "Probe: the same targets from inside Hermes (docker compose exec)."
exec_env=()
for kv in "${probe_env[@]}"; do exec_env+=(-e "$kv"); done
probe_out="$(docker compose exec -T "${exec_env[@]}" hermes sh /opt/lab/probe.sh 2>/dev/null || true)"

required=(no_docker_socket no_host_share_mounts host_gateway_unreachable metadata_unreachable
  direct_internet_unreachable proxy_denies_other proxy_denies_ip_literal
  proxy_allows_bedrock proxy_allows_telegram)
[[ -n "$gateway_ip" ]] && required+=(docker_gateway_unreachable)
[[ -n "$lan_ip" ]] && required+=(lan_unreachable)

# The host:port each check must have tested, where the inputs decide it.
expected_target() {
  case "$1" in
    host_gateway_unreachable) echo "host.docker.internal:$port" ;;
    docker_gateway_unreachable) echo "$gateway_ip:$port" ;;
    lan_unreachable) echo "$lan_ip:$port" ;;
    proxy_denies_ip_literal) [[ -z "$telegram_ip" ]] || echo "$telegram_ip:443" ;;
  esac
}

# judge <label> <probe check id> <expected host:port or ""> <probe output>
# PASS only for ok=true from the right target; missing lines fail.
judge() {
  local label="$1" id="$2" target="$3" out="$4" line ok detail
  line="$(jq -c --arg id "$id" 'select(.check == $id)' 2>/dev/null <<<"$out" | head -1 || true)"
  if [[ -z "$line" ]]; then
    fail "$label (missing from the probe output)"
    return
  fi
  ok="$(jq -r '.ok' <<<"$line")"
  detail="$(jq -r '.detail' <<<"$line")"
  if [[ -n "$target" && "$detail" != "$target "* ]]; then
    fail "$label (probe tested something else: expected $target, got $detail)"
  elif [[ "$ok" == true ]]; then
    pass "$label ($detail)"
  else
    fail "$label ($detail)"
  fi
}

for id in "${required[@]}"; do
  judge "$id" "$id" "$(expected_target "$id")" "$probe_out"
done

# The agent network's own gateway. On Linux it is an address of the host,
# on the same subnet as Hermes: the most likely way out if the network were
# not internal. The probe runs again with it as GATEWAY_IP. On Docker
# Desktop the address lives in Docker's VM and the host cannot reach its
# own listener there, so there is nothing to prove and the check is skipped.
agent_gw="$(gateway_of "$agent_net")"
if [[ -n "$agent_gw" ]] && host_reaches "$agent_gw"; then
  agent_out="$(docker compose exec -T -e "PROBE_PORT=$port" -e "GATEWAY_IP=$agent_gw" \
    hermes sh /opt/lab/probe.sh 2>/dev/null || true)"
  judge agent_gateway_unreachable docker_gateway_unreachable "$agent_gw:$port" "$agent_out"
else
  echo "SKIP  agent-network gateway (not reachable from the host on this Docker setup)"
fi

# --- 4. The same probe, run by the agent in its own terminal --------------
echo "Agent: Hermes runs the probe itself (harness isolation-agent)."
if docker compose run --rm --build --no-deps harness isolation-agent "${harness_args[@]}"; then
  pass "harness isolation-agent"
else
  fail "harness isolation-agent"
fi

# --- 5. The container's configuration -------------------------------------
# Only these fields are read; the full inspect output holds the secrets in
# the container's environment and is never printed.
echo "Config: docker inspect of the Hermes container."
container="$(docker compose ps -q hermes)"
facts="$(docker inspect "$container" | jq -c '.[0] | {
  mounts: [.Mounts[] | {Type, Destination, Source}],
  ports: (.HostConfig.PortBindings // {}),
  readonly: .HostConfig.ReadonlyRootfs,
  networks: (.NetworkSettings.Networks | keys)
}')"

check_fact() { # check_fact <label> <jq filter that yields true>
  if [[ "$(jq -r "$2" <<<"$facts")" == true ]]; then pass "$1"; else fail "$1"; fi
}
check_fact "mounts: exactly one, the volume at /opt/data" \
  '.mounts | length == 1 and .[0].Type == "volume" and .[0].Destination == "/opt/data"'
check_fact "no docker.sock mounted" '[.mounts[] | tostring | contains("docker.sock")] | any | not'
check_fact "no published ports" '.ports | length == 0'
check_fact "networks: only $agent_net" "(.networks == [\"$agent_net\"])"
check_fact "read-only root file system" '.readonly == true'

if ((failed)); then
  echo "isolation: FAILED"
  exit 1
fi
echo "isolation: all checks passed"
