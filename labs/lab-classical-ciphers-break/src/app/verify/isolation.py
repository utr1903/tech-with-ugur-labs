"""Auditing the lab's own walls: what Eve and the wire can reach.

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

# Names that would hand Eve the plaintext.
_PLAINTEXT = ("messages.txt", "sample-folder")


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
    """Checks that Eve mounts neither the message source nor the sample folder."""
    # The message source and the sample folder are the truth she must not see.
    bad = [
        m.target
        for m in eve.mounts
        if any(p in m.source or p in m.target for p in _PLAINTEXT)
    ]
    return _verdict(
        "eve-no-plaintext-mount", [f"mounts {t}" for t in bad], "no plaintext source"
    )


def _no_seed(eve: Service) -> Check:
    """Checks that no environment entry or command word of Eve's names a seed."""
    # A seed would let her regenerate every key, so it must not appear anywhere.
    bad = [w.split("=")[0] for w in eve.words if "seed" in w.lower()]
    return _verdict("eve-no-seed", [f"{w} mentions a seed" for w in bad], "no seed")


def _no_network(eve: Service) -> Check:
    """Checks that Eve has no network."""
    # Without a network she cannot ask alice, bob or anyone else for help.
    mode = eve.network_mode
    return _verdict(
        "eve-no-network",
        [] if mode == "none" else [f"network_mode is {mode!r}, not 'none'"],
        "network_mode is none",
    )


def _inputs_read_only(eve: Service, names: frozenset[str]) -> Check:
    """Checks that every mount of Eve's except the findings is read-only."""
    # A writable input would let her alter the evidence the verifier judges.
    bad = [
        m.target
        for m in eve.mounts
        if not m.read_only
        and m.source not in names
        and not m.target.endswith(_FINDINGS)
    ]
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
        _inputs_read_only(eve, findings),
        _findings_holders(services, config),
        _no_keys("wire", services, config),
    )
