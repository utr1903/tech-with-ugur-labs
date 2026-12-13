"""`make isolation`: reading the rendered Compose file into plain values.

`docker compose config --format json` renders volumes as objects,
environment as a mapping and the command as a list or null. This
module turns that JSON into small frozen values the isolation audit
can question, and refuses input of any other shape, because an audit
that cannot read its input must not pass.
"""

from __future__ import annotations

import posixpath
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass

from app.errors import VerificationError


@dataclass(frozen=True)
class Mount:
    """One mount of a service as Compose renders it."""

    type: str
    source: str
    target: str
    read_only: bool


@dataclass(frozen=True)
class Service:
    """What the audit needs to know about one service."""

    network_mode: str | None
    words: tuple[str, ...]
    argv: tuple[str, ...]
    env_names: tuple[str, ...]
    inherited: tuple[str, ...]
    mounts: tuple[Mount, ...]


def _mapping(value: object, what: str) -> Mapping[str, object]:
    """Returns `value` as a mapping, or raises `VerificationError`."""
    if not isinstance(value, Mapping):
        raise VerificationError(f"{what} must be a mapping")
    return value


def _sequence(value: object, what: str) -> Sequence[object]:
    """Returns `value` as a list, treating a missing value as empty."""
    # Compose renders an unset list as null or leaves it out.
    if value is None:
        return ()
    if not isinstance(value, list):
        raise VerificationError(f"{what} must be a list")
    return value


def _mount(raw: object, where: str) -> Mount:
    """Parses one rendered volume object."""
    entry = _mapping(raw, f"a volume of {where}")
    # An anonymous volume renders without a source, so "" stands for it;
    # a mount with no readable target cannot be audited and must not pass.
    source, target = entry.get("source", ""), entry.get("target")
    if not isinstance(source, str) or not isinstance(target, str):
        raise VerificationError(f"a volume of {where} lacks a text source or target")
    kind = entry.get("type", "")
    # Only an explicit `read_only: true` counts: anything Compose leaves
    # out is writable, so the audit assumes the worst.
    return Mount(
        kind if isinstance(kind, str) else "",
        source,
        target,
        entry.get("read_only") is True,
    )


# Fields that hand a service access it did not list in its own volumes
# or that open a way out of its sandbox.
_INHERITING_FIELDS = (
    "volumes_from",
    "secrets",
    "configs",
    "extends",
    "env_file",
    "ports",
    "networks",
)


def _argv(raw: Mapping[str, object]) -> tuple[str, ...]:
    """Collects every element of the command and the entrypoint."""
    words: list[str] = []
    for field in ("command", "entrypoint"):
        value = raw.get(field)
        # Compose renders a command as a list, but a plain string is legal.
        items = [value] if isinstance(value, str) else _sequence(value, field)
        words.extend(str(item) for item in items)
    return tuple(words)


def _service(raw: object, name: str) -> Service:
    """Parses one service of the rendered configuration."""
    entry = _mapping(raw, f"service {name}")
    # A service without network_mode joins a network, so None is kept
    # apart from "none" rather than defaulted to it.
    mode = entry.get("network_mode")
    # Compose leaves the environment out when it is empty.
    env = _mapping(entry.get("environment") or {}, f"environment of {name}")
    argv = _argv(entry)
    # `words` joins environment and command, so a seed is caught wherever
    # it hides; `inherited` keeps only the fields that are actually set.
    return Service(
        mode if isinstance(mode, str) else None,
        tuple(f"{k}={v}" for k, v in env.items()) + argv,
        argv,
        tuple(env),
        tuple(f for f in _INHERITING_FIELDS if entry.get(f)),
        tuple(_mount(v, name) for v in _sequence(entry.get("volumes"), name)),
    )


def parse_services(config: Mapping[str, object]) -> dict[str, Service]:
    """Parses every service, requiring Eve and the wire to be present."""
    raw = _mapping(config.get("services"), "services")
    services = {name: _service(entry, name) for name, entry in raw.items()}
    for required in ("eve", "wire"):
        if required not in services:
            raise VerificationError(f"service {required} is missing")
    return services


def volume_names(config: Mapping[str, object], logical: str) -> frozenset[str]:
    """Returns every name the logical volume goes by in the rendered file."""
    # Compose may show a volume by its short name or its project-prefixed one.
    declared = config.get("volumes")
    entry = declared.get(logical) if isinstance(declared, Mapping) else None
    named = entry.get("name") if isinstance(entry, Mapping) else None
    return frozenset({logical, named} if isinstance(named, str) else {logical})


def mounts_of(
    services: Mapping[str, Service], logical: str, names: frozenset[str]
) -> Iterator[tuple[str, Mount]]:
    """Yields (service name, mount) for every mount of the logical volume."""
    for name, service in services.items():
        for mount in service.mounts:
            # By source (the volume's name) or by target (its folder
            # name), so renaming one side cannot hide a mount.
            if mount.source in names or posixpath.basename(mount.target) == logical:
                yield name, mount
