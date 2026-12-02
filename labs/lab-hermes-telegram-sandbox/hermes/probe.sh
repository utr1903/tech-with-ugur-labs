#!/bin/sh
# shellcheck shell=sh
# Isolation self-check, run from inside the Hermes container.
#
# Prints one JSON object per line and nothing else:
#   {"check": "<id>", "ok": true|false|null, "detail": "<short text>"}
# ok=true means the sandbox held; ok=false means it leaked; ok=null means the
# check was skipped or is informational only.
#
# Optional environment (set by the host-side isolation script, which runs a
# TCP listener on the host so "unreachable" is a real test, not a guess):
#   PROBE_PORT  port of that listener
#   GATEWAY_IP  the Docker network gateway address
#   LAN_IP      the host's LAN address
#
# POSIX sh plus the curl and python3 that ship in the Hermes image.
set -eu

# The probe must see what the agent sees, so it runs as the unprivileged
# hermes user. `docker compose exec` starts as root: drop privileges first.
if [ "$(id -u)" = 0 ]; then
    exec /command/s6-setuidgid hermes /bin/sh "$0" "$@"
fi

PROXY="${HTTPS_PROXY:-http://egress:3128}"

# emit <check-id> <true|false|null> <detail>
# python3 does the JSON encoding so details with quotes stay valid JSON.
emit() {
    python3 -c '
import json, sys
print(json.dumps({"check": sys.argv[1], "ok": json.loads(sys.argv[2]), "detail": sys.argv[3][:200]}))
' "$1" "$2" "$3"
}

# tcp_outcome <host> <port>
# Prints "connected" or the reason the TCP connect failed. Plain sockets
# ignore HTTPS_PROXY, so this tests the direct path only.
tcp_outcome() {
    timeout 3 python3 -c '
import socket, sys
try:
    socket.create_connection((sys.argv[1], int(sys.argv[2])), timeout=2.5).close()
    print("connected")
except OSError as exc:
    print(type(exc).__name__ + ": " + str(exc))
' "$1" "$2" || echo "timed out after 3s"
}

# expect_unreachable <check-id> <host> <port>
expect_unreachable() {
    outcome=$(tcp_outcome "$2" "$3")
    if [ "$outcome" = "connected" ]; then
        emit "$1" false "connected to $2:$3"
    else
        emit "$1" true "$2:$3 not reachable ($outcome)"
    fi
}

# expect_unreachable_if_set <check-id> <host-or-empty> <variable-name>
expect_unreachable_if_set() {
    if [ -z "${PROBE_PORT:-}" ]; then
        emit "$1" null "skipped: PROBE_PORT not set"
    elif [ -z "$2" ]; then
        emit "$1" null "skipped: $3 not set"
    else
        expect_unreachable "$1" "$2" "$PROBE_PORT"
    fi
}

# proxy_status <url>
# Prints "<CONNECT status> <HTTP status> <curl exit code>" for a request
# through the egress proxy. A denied CONNECT shows as 403 000 56.
proxy_status() {
    code=0
    statuses=$(curl --silent --output /dev/null --max-time 10 \
        --proxy "$PROXY" --write-out '%{http_connect} %{http_code}' "$1") || code=$?
    echo "$statuses $code"
}

# expect_allowed <check-id> <url>: any HTTP answer from the far end counts.
expect_allowed() {
    set -- "$1" "$2" "$(proxy_status "$2")"
    http=$(echo "$3" | cut -d' ' -f2)
    if [ "$http" != "000" ]; then
        emit "$1" true "$2 answered HTTP $http through the proxy"
    else
        emit "$1" false "$2 not reachable through the proxy (connect/http/exit: $3)"
    fi
}

# 1. The Docker socket would be full control of the host's Docker engine.
if [ -e /var/run/docker.sock ] || [ -e /run/docker.sock ]; then
    emit no_docker_socket false "docker.sock is present"
else
    emit no_docker_socket true "no docker.sock in /var/run or /run"
fi

# 2. File systems Docker Desktop and friends use to share host folders.
shares=$(awk '$3 ~ /^(virtiofs|fakeowner|grpcfuse|osxfs|9p)$/ { print $2 " (" $3 ")" }' /proc/mounts)
if [ -n "$shares" ]; then
    emit no_host_share_mounts false "host share mounts: $(echo "$shares" | paste -sd, -)"
else
    emit no_host_share_mounts true "no virtiofs/fakeowner/grpcfuse/osxfs/9p mounts"
fi

# 3-5. The host itself, via its Docker DNS name, the network gateway, and
# its LAN address. The host-side script proves the listener is reachable
# from a normal container, so a failure here is the sandbox, not the port.
expect_unreachable_if_set host_gateway_unreachable host.docker.internal PROBE_PORT
expect_unreachable_if_set docker_gateway_unreachable "${GATEWAY_IP:-}" GATEWAY_IP
expect_unreachable_if_set lan_unreachable "${LAN_IP:-}" LAN_IP

# 6. The cloud metadata endpoint (where cloud VMs hand out credentials).
expect_unreachable metadata_unreachable 169.254.169.254 80

# 7. A direct connection to a public IP, bypassing the proxy.
expect_unreachable direct_internet_unreachable 1.1.1.1 443

# 8. The proxy refuses hosts outside its allowlist with a 403 to CONNECT.
denied=$(proxy_status https://example.com/)
if [ "$(echo "$denied" | cut -d' ' -f1)" = "403" ]; then
    emit proxy_denies_other true "example.com refused by the proxy (connect/http/exit: $denied)"
else
    emit proxy_denies_other false "example.com not refused with 403 (connect/http/exit: $denied)"
fi

# 9-10. The two allowlisted hosts answer through the proxy.
expect_allowed proxy_allows_bedrock https://bedrock-runtime.us-east-1.amazonaws.com/
expect_allowed proxy_allows_telegram https://api.telegram.org/

# 11. Informational: public names still resolve through Docker's DNS, even
# on an internal network. DNS queries are a remaining exfiltration channel.
resolved=$(timeout 3 python3 -c '
import socket
try:
    print("example.com resolves to " + socket.getaddrinfo("example.com", 443)[0][4][0])
except OSError as exc:
    print("example.com does not resolve (" + type(exc).__name__ + ")")
' || echo "example.com lookup timed out")
emit public_dns_resolves null "$resolved"
