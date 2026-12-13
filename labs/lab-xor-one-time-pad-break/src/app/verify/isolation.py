"""`make isolation`: auditing the cast table, what Eve and the wire reach.

The lecture's claim is that Eve works from ciphertext alone. That holds
only if the Compose file really keeps keys, plaintext and the seed away
from her, so this audit reads the rendered configuration and checks
every wall. Input of the wrong shape is itself a failure.
"""

from __future__ import annotations

from collections.abc import Mapping

from app.errors import VerificationError
from app.verify.checks import Check
from app.verify.compose_model import Service, mounts_of, parse_services, volume_names

# Eve's output folder: the only mount of hers that may be writable.
_FINDINGS = "findings"

# Names that would hand Eve the plaintext; "corpus" catches a bind of
# the whole folder that holds the message source, and "sample-addition"
# the note added before the second snapshot of step 4.
_PLAINTEXT = ("messages.txt", "sample-folder", "sample-addition", "corpus")

# Eve's whole filesystem access: volume name -> must it be read-only.
_EVE_MOUNTS = {"capture": True, "disk": True, "findings": False}

# The only environment variables Eve may have: the log level and the
# folders and files the app reads, none of which carries a secret.
_EVE_ENVIRONMENT = (
    "LOG_LEVEL",
    "CAPTURE_DIR",
    "DISK_DIR",
    "FINDINGS_DIR",
    "STATISTICS_FILE",
)


def _verdict(name: str, problems: list[str], fine: str) -> Check:
    """Builds a check that passes exactly when `problems` is empty."""
    # Every wall reports the same way: the problems found, or one line of reassurance.
    return Check(name, not problems, "; ".join(problems) or fine)


def _no_keys(
    who: str, services: Mapping[str, Service], config: Mapping[str, object]
) -> Check:
    """Checks that `who` mounts no keys volume."""
    # With the keys, Eve could read the answer and the wire could decrypt
    # what it carries; either would void the lecture's premise.
    held = [
        m.target
        for n, m in mounts_of(services, "keys", volume_names(config, "keys"))
        if n == who
    ]
    return _verdict(
        f"{who}-no-keys-volume", [f"mounts keys at {t}" for t in held], "no keys volume"
    )


def _no_plaintext(eve: Service) -> Check:
    """Checks that Eve mounts no message source, sample folder or added note."""
    # The message source, the sample folder and the added note are the
    # truth she must not see.
    bad = [
        m.target
        for m in eve.mounts
        if any(p in m.source or p in m.target for p in _PLAINTEXT)
    ]
    return _verdict(
        "eve-no-plaintext-mount", [f"mounts {t}" for t in bad], "no plaintext source"
    )


def _no_seed(eve: Service) -> Check:
    """Checks that no command, entrypoint or environment entry names a seed."""
    # The pads never depend on the seed, but the scenario does: with it she
    # could redraw which messages were sent and the key length L.
    bad = [w.split("=")[0] for w in eve.words if "seed" in w.lower()]
    return _verdict("eve-no-seed", [f"{w} mentions a seed" for w in bad], "no seed")


def _no_network(eve: Service) -> Check:
    """Checks that Eve has no network and publishes no port."""
    # Without a network she cannot ask alice, bob or anyone else for help.
    mode = eve.network_mode
    problems = [] if mode == "none" else [f"network_mode is {mode!r}, not 'none'"]
    problems += [f"has {f}" for f in eve.inherited if f in ("networks", "ports")]
    return _verdict("eve-no-network", problems, "network_mode is none")


def _no_inheritance(eve: Service) -> Check:
    """Checks that Eve borrows no access from another service or a file."""
    # `volumes_from` would copy alice's keys mount; secrets, configs and
    # env files would bring in values that are not in her listed settings.
    problems = [f"has {f}" for f in eve.inherited if f not in ("networks", "ports")]
    return _verdict("eve-no-inherited-access", problems, "nothing inherited")


def _environment(eve: Service) -> Check:
    """Checks that Eve's environment holds only allow-listed variables."""
    bad = [n for n in eve.env_names if n not in _EVE_ENVIRONMENT]
    return _verdict(
        "eve-environment-allow-list",
        [f"{n} is not allowed" for n in bad],
        "only log level and path settings",
    )


def _mount_allow_list(eve: Service, config: Mapping[str, object]) -> Check:
    """Checks that Eve has exactly the capture, disk and findings volumes."""
    # An allow-list, not a deny-list: any bind, tmpfs or other volume is
    # a leak by default, whatever it is called or wherever it points.
    wanted = {
        name: (volume_names(config, name), read_only)
        for name, read_only in _EVE_MOUNTS.items()
    }
    problems: list[str] = []
    seen: set[str] = set()
    for mount in eve.mounts:
        match = next(
            (n for n, (names, _) in wanted.items() if mount.source in names), None
        )
        if mount.type != "volume" or match is None or match in seen:
            problems.append(f"{mount.type or '?'} mount {mount.target} is not allowed")
            continue
        seen.add(match)
        if mount.read_only != wanted[match][1]:
            problems.append(f"{match} has the wrong access mode")
    problems += [f"{n} is not mounted" for n in wanted if n not in seen]
    return _verdict(
        "eve-mounts-allow-list",
        problems,
        "capture and disk read-only, findings writable",
    )


def _inputs_read_only(eve: Service, names: frozenset[str]) -> Check:
    """Checks that every mount of Eve's except the findings is read-only."""
    # The findings exemption goes by the volume's own name, never by a
    # target path that any mount could imitate. A writable input would
    # let her alter the evidence the verifier judges.
    bad = [m.target for m in eve.mounts if not m.read_only and m.source not in names]
    return _verdict(
        "eve-inputs-read-only",
        [f"{t} is writable" for t in bad],
        "all inputs read-only",
    )


def _findings_holders(
    services: Mapping[str, Service], config: Mapping[str, object]
) -> Check:
    """Checks that only Eve (read-write) and the verifier (read-only) mount findings."""
    held = dict(mounts_of(services, _FINDINGS, volume_names(config, _FINDINGS)))
    # Eve must write her findings, the verifier may only read them, and
    # no other role may touch them, or the verdict could be tampered with.
    problems = [f"mounted by {n}" for n in sorted(set(held) - {"eve", "verifier"})]
    if "eve" not in held or held["eve"].read_only:
        problems.append("eve cannot write it")
    if "verifier" in held and not held["verifier"].read_only:
        problems.append("the verifier can write it")
    return _verdict(
        "findings-only-eve-and-verifier",
        problems,
        "eve writes it, the verifier reads it, nobody else",
    )


def check_isolation(config: Mapping[str, object]) -> tuple[Check, ...]:
    """Audits the rendered Compose configuration against every wall."""
    try:
        services = parse_services(config)
    except VerificationError as err:
        # Unreadable input must fail loudly rather than pass by default.
        return (
            Check("compose-config", False, f"cannot read the configuration: {err}"),
        )
    eve = services["eve"]
    findings = volume_names(config, _FINDINGS)
    return (
        _no_keys("eve", services, config),
        _no_plaintext(eve),
        _no_seed(eve),
        _no_network(eve),
        _no_inheritance(eve),
        _environment(eve),
        _mount_allow_list(eve, config),
        _inputs_read_only(eve, findings),
        _findings_holders(services, config),
        _no_keys("wire", services, config),
    )
