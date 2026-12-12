"""Judging Eve: did each break really recover what was sent or sealed?

The verifier is the one role that holds both the truth and Eve's
findings. Each function here compares one finding with the truth and
returns a `Check`; nothing is printed and no key value ever appears in
a detail, only whether the keys matched.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.attacks.findings import Finding
from app.errors import LabError
from app.keys.generate import KeySet
from app.keys.store import Sent
from app.tuning import CONTROL_MAX_ACCURACY
from app.vault.sectors import unseal


@dataclass(frozen=True)
class Check:
    """One verdict: its name, whether it passed and why, in a few words."""

    name: str
    passed: bool
    detail: str


def accuracy(recovered: str, truth: str) -> float:
    """Returns the share of positions of `truth` that `recovered` gets right."""
    # An empty truth has nothing to recover, so it scores nothing.
    if not truth:
        return 0.0
    # accuracy = |{i : recovered_i = truth_i}| / |truth|; a missing or
    # extra letter is never a match, so a wrong length cannot score 1.
    matches = sum(r == t for r, t in zip(recovered, truth, strict=False))
    return matches / max(len(recovered), len(truth))


def check_network(sent: Sent, finding: Finding, *, minimum: float) -> Check:
    """Checks that a break of captured traffic recovered what was sent."""
    name = f"{sent.cipher}-network"
    letters = "".join(sent.messages)
    score = accuracy("".join(finding.plaintexts), letters)
    # At 1.0 the lecture claims the exact key; below it (substitution)
    # letters that never occur cannot be known, so only the text counts.
    exact = minimum == 1.0
    key_equal = finding.key == sent.key
    passed = score >= minimum and (key_equal or not exact)
    detail = f"accuracy {score:.1%} over {len(letters)} letters"
    if exact:
        detail += f", key {'matches' if key_equal else 'differs'}"
    else:
        detail += f" (needs {minimum:.0%})"
    return Check(name, passed, detail)


def check_control(sent: Sent, finding: Finding) -> Check:
    """Checks that the one-time key held: a poor guess, never a confident one."""
    score = accuracy("".join(finding.plaintexts), "".join(sent.messages))
    # The control must resist: low accuracy and no claim of success.
    passed = score <= CONTROL_MAX_ACCURACY and not finding.confident
    verdict = "confident" if finding.confident else "not confident"
    return Check(
        "control",
        passed,
        f"accuracy {score:.1%} (at most {CONTROL_MAX_ACCURACY:.0%}), {verdict}",
    )


def _true_key(target: str, keys: KeySet) -> tuple[int, ...]:
    """Returns the key the vault sealed the image of `target` with."""
    return (keys.disk_shift,) if target == "disk-shift" else keys.disk_vigenere


def unseals_to(image: bytes, target: str, key: tuple[int, ...], archive: bytes) -> bool:
    """Tells whether unsealing `image` with `key` gives exactly `archive`."""
    # A key outside what the vault accepts cannot unseal anything.
    try:
        return unseal(image, cipher=target.removeprefix("disk-"), key=key) == archive
    except LabError:
        return False


def check_disk(
    target: str, finding: Finding, keys: KeySet, image: bytes, archive: bytes
) -> Check:
    """Checks a disk break: equal key, confirmed, and the archive comes back."""
    key_equal = finding.key == _true_key(target, keys)
    # The decisive test: the FOUND key, not the true one, must open the disk.
    opens = unseals_to(image, target, finding.key, archive)
    parts = (
        f"key {'matches' if key_equal else 'differs'}",
        "ustar confirmed" if finding.confident else "ustar not confirmed",
        "found key opens the image" if opens else "found key does not open the image",
    )
    return Check(target, key_equal and finding.confident and opens, ", ".join(parts))
