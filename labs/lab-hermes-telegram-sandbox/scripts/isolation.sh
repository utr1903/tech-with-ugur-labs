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

project=twu-hermes-tg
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
if [[ "$(uname -s)" == Darwin ]]; then
  lan_ip="$(ipconfig getifaddr en0 2>/dev/null || true)"
else
  lan_ip="$(hostname -I 2>/dev/null | awk '{print $1}' || true)"
fi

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
network_gw="$(docker network inspect "$outside_net" -f '{{range .IPAM.Config}}{{.Gateway}} {{end}}' \
  | tr ' ' '\n' | grep -E '^[0-9.]+$' | head -1 || true)"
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

# The host:port each host check must have tested.
expected_target() {
  case "$1" in
    host_gateway_unreachable) echo "host.docker.internal:$port" ;;
    docker_gateway_unreachable) echo "$gateway_ip:$port" ;;
    lan_unreachable) echo "$lan_ip:$port" ;;
  esac
}

for id in "${required[@]}"; do
  line="$(jq -c --arg id "$id" 'select(.check == $id)' 2>/dev/null <<<"$probe_out" | head -1 || true)"
  if [[ -z "$line" ]]; then
    fail "$id (missing from the probe output)"
    continue
  fi
  ok="$(jq -r '.ok' <<<"$line")"
  detail="$(jq -r '.detail' <<<"$line")"
  target="$(expected_target "$id")"
  if [[ -n "$target" && "$detail" != "$target "* ]]; then
    fail "$id (probe tested something else: expected $target, got $detail)"
  elif [[ "$ok" == true ]]; then
    pass "$id ($detail)"
  else
    fail "$id ($detail)"
  fi
done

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
