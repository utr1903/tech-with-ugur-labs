"""`make verify`: which inputs feed which check, group by group.

Each plan lists one group's rows in lecture order as (name, make)
pairs. `make` reads its inputs from the evidence only when it runs, so
a missing input fails that row alone (see `session`).
"""

from __future__ import annotations

from collections.abc import Callable

from app.attacks.findings import (
    ColumnFinding,
    ControlFinding,
    CribFinding,
    DiskFinding,
    SnapshotFinding,
)
from app.vault.contents import ADDITION
from app.verify import checks, control, theory, works
from app.verify.checks import Check
from app.verify.evidence import Evidence

# One group's rows: each name with the function that computes its check.
type Plan = tuple[tuple[str, Callable[[], Check]], ...]


def works_plan(ev: Evidence) -> Plan:
    """The "it works" rows: the real pads open what went out."""

    def otp_wire() -> Check:
        """Decrypts the strict capture with the real pad and audits the offsets."""
        return works.check_otp_wire(
            ev.sent("otp"), ev.capture("otp"), ev.pad("otp-wire"), ev.used
        )

    def disk(target: str, key: str) -> Callable[[], Check]:
        """Unseals every image of `target` with the pad or key named `key`."""

        def make() -> Check:
            """Pairs each image with the archive it must open to."""
            plain = ev.archives(target)
            pairs = tuple((ev.image(name), plain[name]) for name in plain)
            repeat = target == "repeat"
            return works.check_disk(f"{target} disk", pairs, ev.pad(key), repeat=repeat)

        return make

    def restart_wire() -> Check:
        """Decrypts the restart capture with the real pad."""
        return works.check_restart_wire(
            ev.sent("restart"), ev.capture("restart"), ev.pad("restart-wire")
        )

    return (
        ("otp wire", otp_wire),
        ("otp disk", disk("otp", "otp-disk")),
        ("snapshot disk", disk("snapshot", "snapshot-disk")),
        ("repeat disk", disk("repeat", "repeat-disk")),
        ("restart wire", restart_wire),
    )


def breaks_plan(ev: Evidence) -> Plan:
    """The "it breaks" rows: each finding of steps 3 to 5 against the truth."""

    def restart() -> tuple[bytes, ...]:
        """The twenty messages sent under the restarted pad."""
        return ev.sent("restart").messages

    def disk() -> DiskFinding:
        """Eve's finding on the repeating-key image."""
        return ev.finding("disk", DiskFinding)

    def snapshots() -> Check:
        """Compares the snapshot finding with the two real archives."""
        finding = ev.finding("snapshot", SnapshotFinding)
        plain = ev.archives("snapshot")
        return checks.check_snapshots(
            finding, plain["snapshot-1"], plain["snapshot-2"], ADDITION, ev.addition
        )

    return (
        (
            "crib-drag",
            lambda: checks.check_crib_drag(
                ev.finding("cribdrag", CribFinding), restart()
            ),
        ),
        (
            "many-time pad",
            lambda: checks.check_many_time_pad(
                ev.finding("restart", ColumnFinding), restart()
            ),
        ),
        ("snapshots", snapshots),
        (
            "key length",
            lambda: checks.check_key_length(disk(), ev.scenario.repeat_length),
        ),
        ("key", lambda: checks.check_key(disk(), ev.pad("repeat-disk"))),
        (
            "zero padding",
            lambda: checks.check_zero_padding(disk(), ev.pad("repeat-disk")),
        ),
    )


def control_plan(ev: Evidence) -> Plan:
    """The control rows: what each attack recovered from the pad used properly."""

    def found() -> ControlFinding:
        """Eve's control finding."""
        return ev.finding("otp", ControlFinding)

    def otp() -> tuple[bytes, ...]:
        """The messages actually sent under the strict pad."""
        return ev.sent("otp").messages

    def decoy() -> Check:
        """Checks the decoy key against the first frame and its real pad bytes."""
        frame = ev.capture("otp")[0]
        end = frame.offset + len(frame.ciphertext)
        pad = ev.pad("otp-wire")[frame.offset : end]
        return control.check_decoy(found(), frame.ciphertext, pad)

    return (
        ("crib-drag fails", lambda: control.check_crib_fails(found().crib, otp())),
        (
            "column solve fails",
            lambda: control.check_column_fails(found().columns, otp()),
        ),
        ("no key length", lambda: control.check_no_key_length(found().disk)),
        ("no padding key", lambda: control.check_no_padding_key(found().disk)),
        ("decoy key", decoy),
    )


def theory_plan(ev: Evidence) -> Plan:
    """The theory rows: the counting, the pad cancelling, the Hamming distances."""

    def counts() -> tuple[int, ...]:
        """The corpus byte counts the prior Pr[M = m] is made from."""
        return ev.english.bytes_model.counts

    def hamming() -> Check:
        """Runs the experiment on the restart session's messages, joined."""
        plaintext = b"".join(ev.sent("restart").messages)
        return theory.check_hamming(
            theory.hamming_experiment(plaintext, ev.scenario.seed)
        )

    return (
        ("uniform key", lambda: theory.check_uniform_key(counts())),
        ("one bit fixed", lambda: theory.check_one_bit_fixed(counts())),
        ("one-byte key", theory.check_one_byte_key),
        (
            "pad cancels",
            lambda: theory.check_pad_cancels(
                ev.capture("restart"), ev.sent("restart").messages
            ),
        ),
        ("Hamming distance", hamming),
    )
