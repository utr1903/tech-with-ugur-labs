"""`make verify`: running every check of one session, in lecture order.

A step that has not run yet makes only its own checks fail, each with
the message of the step to run, so the table is always complete.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from functools import partial

from app.ciphers.alphabet import to_symbols
from app.errors import LabError
from app.logging_setup import Logger
from app.settings import Settings
from app.tuning import MIN_SUBSTITUTION_ACCURACY
from app.verify.checks import Check, check_control, check_disk, check_network
from app.verify.evidence import Evidence
from app.verify.theory import IndexPoint, check_theory, index_experiment
from app.verify.works import check_works_network, check_works_vault

# The ciphers whose captured traffic is judged, then the control.
_LETTER_CIPHERS = ("caesar", "substitution", "vigenere")
_DISKS = ("shift", "vigenere")


def _guarded(name: str, make: Callable[[], Check], log: Logger) -> Check:
    """Runs one check; a missing input becomes a FAIL naming the step."""
    try:
        return make()
    except LabError as err:
        log.warning("Check could not run.", check=name, reason=str(err))
        return Check(name, False, f"not run: {err}")


def _attempt[T](make: Callable[[], T], log: Logger) -> T | None:
    """Loads one input for the theory checks, or None if its step is missing."""
    try:
        return make()
    except LabError as err:
        log.warning("Input unavailable.", reason=str(err))
        return None


def _network_check(ev: Evidence, cipher: str, log: Logger) -> Check:
    """Judges Eve's break of one cipher's captured traffic."""
    # Caesar and Vigenere must be recovered exactly; a substitution key
    # may leave never-used letters undetermined, so only accuracy counts.
    minimum = MIN_SUBSTITUTION_ACCURACY if cipher == "substitution" else 1.0
    return _guarded(
        f"{cipher}-network",
        lambda: check_network(ev.sent(cipher), ev.finding(cipher), minimum=minimum),
        log,
    )


def _control_check(ev: Evidence, log: Logger) -> Check:
    """Judges Eve's failed attempt on the one-time key."""
    # Guarded like every check: before `make control` has run, the table
    # still gets a control row, a FAIL that names the missing step.
    return _guarded(
        "control",
        lambda: check_control(ev.sent("control"), ev.finding("control")),
        log,
    )


def _disk_check(ev: Evidence, disk: str, log: Logger) -> Check:
    """Judges Eve's break of one sealed image against the true disk key."""
    # The archive travels with the image and key: a key that matches but
    # does not reopen the original archive would still be a failed break.
    return _guarded(
        f"disk-{disk}",
        lambda: check_disk(
            f"disk-{disk}",
            ev.finding(f"disk-{disk}"),
            ev.keys,
            ev.image(disk),
            ev.archive,
        ),
        log,
    )


def _works_network_check(ev: Evidence, cipher: str, log: Logger) -> Check:
    """Shows the true key opens what the wire recorded for `cipher`."""
    return _guarded(
        f"works-network-{cipher}",
        lambda: check_works_network(ev.sent(cipher), ev.capture(cipher)),
        log,
    )


def _works_vault_check(ev: Evidence, disk: str, log: Logger) -> Check:
    """Shows the true key opens the sealed image of `disk`."""

    def make() -> Check:
        """Unseals the image with its true key and compares the archive."""
        key = (ev.keys.disk_shift,) if disk == "shift" else ev.keys.disk_vigenere
        return check_works_vault(disk, ev.image(disk), key, ev.archive)

    return _guarded(f"works-vault-{disk}", make, log)


def _points(ev: Evidence, log: Logger) -> tuple[IndexPoint, ...]:
    """Runs the index experiment on the Vigenere session's plaintext."""
    sent = _attempt(lambda: ev.sent("vigenere"), log)
    keys = _attempt(lambda: ev.keys, log)
    if sent is None or keys is None:
        return ()
    # Its own generator keeps the experiment's keys independent of the lab's.
    rng = random.Random(f"{keys.seed}:index")
    return index_experiment(to_symbols("".join(sent.messages)), rng=rng)


def _collect[T](load: Callable[[str], T], log: Logger) -> dict[str, T]:
    """Loads one input per letter cipher, leaving out those not yet produced."""
    found: dict[str, T] = {}
    for cipher in _LETTER_CIPHERS:
        # A step not yet run is simply absent, so each theory check can
        # report its own missing step instead of the whole group failing.
        value = _attempt(partial(load, cipher), log)
        if value is not None:
            found[cipher] = value
    return found


def _theory_checks(ev: Evidence, log: Logger) -> tuple[Check, ...]:
    """Gathers what exists and runs the theory checks over it."""
    english = _attempt(lambda: ev.english, log)
    if english is None:
        return (Check("theory-corpus-index", False, "not run: no English statistics"),)
    return check_theory(
        english,
        _collect(ev.sent, log),
        _collect(ev.capture, log),
        _collect(ev.finding, log),
        _points(ev, log),
    )


def run_checks(settings: Settings, *, log: Logger) -> tuple[Check, ...]:
    """Runs every check of the current session and returns the verdicts."""
    try:
        log.info("Verifying session...")
        ev = Evidence(settings, log)
        checks = (
            *(_network_check(ev, c, log) for c in _LETTER_CIPHERS),
            *(_disk_check(ev, d, log) for d in _DISKS),
            _control_check(ev, log),
            *(_works_network_check(ev, c, log) for c in (*_LETTER_CIPHERS, "control")),
            *(_works_vault_check(ev, d, log) for d in _DISKS),
            *_theory_checks(ev, log),
        )
    except Exception:
        log.exception("Verifying session failed.")
        raise
    else:
        log.info("Verifying session succeeded.", checks=len(checks))
        return checks
