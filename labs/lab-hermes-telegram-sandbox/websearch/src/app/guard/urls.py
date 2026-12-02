"""Parse a URL into a fetch target and check where its host points."""

from __future__ import annotations

import ipaddress
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from urllib.parse import urlsplit

from app.errors import GuardError
from app.guard.addresses import IPAddress, is_public

_ALLOWED_PORTS = {"http": 80, "https": 443}
_BLOCKED_NAMES = {"localhost", "host.docker.internal", "metadata.google.internal"}
_BLOCKED_SUFFIXES = (".localhost", ".internal", ".local")
# Every dot-separated part looks like a number: decimal, octal or hex.
_HOST_CHARS = re.compile(r"[a-z0-9.:-]*")
_NUMERIC_PART = re.compile(r"0x[0-9a-f]*|[0-9]+")

type Resolver = Callable[[str, int], Sequence[str]]


@dataclass(frozen=True)
class Target:
    """A URL that passed the syntax rules, split for fetching."""

    url: str
    scheme: str
    host: str
    port: int
    path_qs: str


def _is_numeric_host(host: str) -> bool:
    return all(_NUMERIC_PART.fullmatch(part) for part in host.split("."))


def _normalise_host(raw: str) -> str:
    """Fold a host to the ASCII form the resolver will see, or refuse it."""
    try:
        host = raw.lower().encode("idna").decode("ascii")
    except UnicodeError:
        raise GuardError("Host is not a valid name") from None
    host = host.rstrip(".")
    if not _HOST_CHARS.fullmatch(host):
        raise GuardError(f"Host {host!r} contains forbidden characters")
    return host


def _check_host(host: str) -> None:
    if not host:
        raise GuardError("URL has no host")
    if host in _BLOCKED_NAMES or host.endswith(_BLOCKED_SUFFIXES):
        raise GuardError(f"Host {host} is an internal name")
    if "%" in host:
        raise GuardError(f"Host {host} carries a zone identifier")
    if _is_numeric_host(host):
        # Only plain dotted-decimal IPv4 survives; ipaddress rejects leading zeros.
        try:
            ipaddress.IPv4Address(host)
        except ValueError:
            raise GuardError(f"Host {host} is a non-standard numeric address") from None


def parse_target(url: str) -> Target:
    """Split a URL into a Target or raise GuardError."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise GuardError("URL could not be parsed") from None
    if parts.scheme not in _ALLOWED_PORTS:
        raise GuardError(f"Scheme {parts.scheme!r} is not http or https")
    if "@" in parts.netloc:
        raise GuardError("URL must not contain credentials")
    host = _normalise_host(parts.hostname or "")
    _check_host(host)
    default_port = _ALLOWED_PORTS[parts.scheme]
    if port is not None and port not in (80, 443):
        raise GuardError(f"Port {port} on {host} is not allowed")
    path_qs = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    return Target(
        url=url,
        scheme=parts.scheme,
        host=host,
        port=port if port is not None else default_port,
        path_qs=path_qs,
    )


def check_resolved(host: str, addrs: Sequence[str]) -> IPAddress:
    """Return the first address if every resolved address is public."""
    if not addrs:
        raise GuardError(f"Host {host} resolved to no addresses")
    parsed: list[IPAddress] = []
    for text in addrs:
        if "%" in text:
            raise GuardError(f"Host {host} resolved to a scoped address")
        try:
            parsed.append(ipaddress.ip_address(text))
        except ValueError:
            raise GuardError(f"Host {host} resolved to an invalid address") from None
    for ip in parsed:
        if not is_public(ip):
            raise GuardError(f"Host {host} resolves to non-public address {ip}")
    return parsed[0]


def resolve_and_check(target: Target, resolve: Resolver) -> IPAddress:
    """Resolve the target host and return a vetted address.

    Exceptions raised by `resolve` propagate unchanged.
    """
    try:
        literal = ipaddress.ip_address(target.host)
    except ValueError:
        return check_resolved(target.host, resolve(target.host, target.port))
    return check_resolved(target.host, [str(literal)])
