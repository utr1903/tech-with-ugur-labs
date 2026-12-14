"""Checks for reading the control finding as a true account of both solvers."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from app.attacks.control_trace import ControlFinding
from app.attacks.findings_codec import encode
from app.keys.conftest import make_entropy
from app.keys.draw import draw_lfsr
from app.logging_setup import Logger
from app.tuning import CONTROL_BITS, CONTROL_TOLERANCE
from app.verify.control import KEY_ROW, complexity_row, control_result
from app.verify.report import Check, stale_hint
from app.verify.scenes_sample_test import control_scene
from app.verify.truth import ControlTruth


def _failed(checks: tuple[Check, ...]) -> set[str]:
    """The names of the rows that did not match."""
    return {check.name for check in checks if not check.passed}


def _text(found: ControlFinding) -> str:
    """The findings file as the break writes it."""
    return json.dumps(encode("control", found), sort_keys=True, indent=2) + "\n"


@pytest.fixture
def scene(sample_folder: Path, log: Logger) -> tuple[ControlTruth, ControlFinding]:
    """The truth and Eve's real trace of one hash-counter session and image."""
    return control_scene(sample_folder, log)


# The two rows that measure the true control keystreams themselves.
_COMPLEXITY = (
    f"wire: shortest register for {CONTROL_BITS} keystream bits",
    f"disk: shortest register for {CONTROL_BITS} keystream bits",
)


def test_the_real_trace_passes_and_its_numbers_are_printed(
    scene: tuple[ControlTruth, ControlFinding],
) -> None:
    # Property: counted bits equal the truth's, counts in range, no key
    # bytes in the file, both keystreams within the band; the notes carry
    # what each solver returned next to "about n/2" for guessing.
    truth, found = scene
    result = control_result(truth, found, _text(found))
    assert [c.name for c in result.checks] == [
        "wire: held-out bits counted",
        "wire: held-out bits matched, in range",
        "disk: held-out bits counted",
        "disk: held-out bits matched, in range",
        KEY_ROW,
        *_COMPLEXITY,
    ]
    assert _failed(result.checks) == set()
    counted = {c.name: c.expected for c in result.checks}
    assert counted["wire: held-out bits counted"] == str(512 * 7)
    assert counted["disk: held-out bits counted"] == str(8 * 512)
    assert counted[_COMPLEXITY[0]] == (
        f"{CONTROL_BITS // 2} give or take {CONTROL_TOLERANCE}"
    )
    bits = found.wire.held_out_bits
    assert (
        f"wire: held-out bits matched: {found.wire.held_out_matched} of {bits}; "
        f"guessing gives about {bits // 2}"
    ) in result.notes
    assert any(n.startswith("disk: LFSR register accepted: ") for n in result.notes)
    assert any(n.startswith("wire: modulus from the gcd rule: ") for n in result.notes)


@pytest.mark.parametrize("medium", ["wire", "disk"])
def test_a_changed_count_of_held_out_bits_fails_only_that_row(
    medium: str, scene: tuple[ControlTruth, ControlFinding]
) -> None:
    # Property: the count is tied to what was sent or sealed, so a record
    # claiming other bits fails "counted", whatever it matched.
    truth, found = scene
    trace = getattr(found, medium)
    bad = dataclasses.replace(
        found,
        **{medium: dataclasses.replace(trace, held_out_bits=trace.held_out_bits + 8)},
    )
    result = control_result(truth, bad, _text(bad))
    assert _failed(result.checks) == {f"{medium}: held-out bits counted"}


def test_a_record_of_no_held_out_bits_fails_both_count_rows(
    scene: tuple[ControlTruth, ControlFinding],
) -> None:
    # Property: 0 of 0 is not a measurement: counted and in-range both fail.
    truth, found = scene
    bad = dataclasses.replace(
        found,
        wire=dataclasses.replace(found.wire, held_out_bits=0, held_out_matched=0),
    )
    assert _failed(control_result(truth, bad, _text(bad)).checks) == {
        "wire: held-out bits counted",
        "wire: held-out bits matched, in range",
    }


def test_an_lfsr_keystream_through_the_same_row_is_outside_the_band() -> None:
    # Property: the row measures the keystream it is given: a register of
    # length 61 gives Lambda = 61, far from 2048, and does not match.
    check = complexity_row("wire", draw_lfsr(61, make_entropy("band")))
    assert (check.found, check.passed) == ("61", False)


@pytest.mark.parametrize("matched", [-1, "bits + 1"])
def test_a_count_out_of_range_fails_its_row(
    matched: int | str, scene: tuple[ControlTruth, ControlFinding]
) -> None:
    # Property: a held-out count below 0 or above the bits compared fails.
    truth, found = scene
    value = found.disk.held_out_bits + 1 if matched == "bits + 1" else -1
    bad = dataclasses.replace(
        found, disk=dataclasses.replace(found.disk, held_out_matched=value)
    )
    result = control_result(truth, bad, _text(bad))
    assert _failed(result.checks) == {"disk: held-out bits matched, in range"}


def test_key_bytes_anywhere_in_the_file_fail_the_key_row(
    scene: tuple[ControlTruth, ControlFinding],
) -> None:
    # Property: a whole secret, or only eight of its bytes, in the file is found.
    truth, found = scene
    whole = _text(found) + truth.secrets[0].hex().upper()
    result = control_result(truth, found, whole)
    assert _failed(result.checks) == {KEY_ROW}
    assert [c.found for c in result.checks if c.name == KEY_ROW] == ["25 of 50"]
    piece = _text(found) + truth.secrets[1][10:18].hex()
    rows = control_result(truth, found, piece).checks
    assert [c.found for c in rows if c.name == KEY_ROW] == ["1 of 50"]


def test_an_accepted_generator_that_matches_everything_is_reported_not_failed(
    scene: tuple[ControlTruth, ControlFinding],
) -> None:
    # Property: the verifier reports what the record says; a register that
    # was accepted and matched every held-out bit is printed as such.
    truth, found = scene
    bits = found.wire.held_out_bits
    won = dataclasses.replace(
        found,
        wire=dataclasses.replace(found.wire, lfsr_accepted=True, held_out_matched=bits),
    )
    result = control_result(truth, won, _text(won))
    assert _failed(result.checks) == set()
    assert any(n.startswith("wire: LFSR register accepted: yes") for n in result.notes)
    assert any(f"matched: {bits} of {bits}" in n for n in result.notes)


def test_findings_that_match_nothing_they_are_compared_with_carry_the_stale_hint(
    scene: tuple[ControlTruth, ControlFinding],
) -> None:
    # Property: the hint is judged on the rows that depend on the finding
    # (the four counts); the two rows computed from the true keys always
    # pass and must not hide it. A good record has no hint.
    truth, found = scene
    hint = stale_hint("control", "send or seal")
    assert hint not in control_result(truth, found, _text(found)).notes
    stale = dataclasses.replace(
        found,
        wire=dataclasses.replace(found.wire, held_out_bits=1, held_out_matched=2),
        disk=dataclasses.replace(found.disk, held_out_bits=1, held_out_matched=2),
    )
    result = control_result(truth, stale, _text(stale))
    assert _failed(result.checks) == {
        "wire: held-out bits counted",
        "wire: held-out bits matched, in range",
        "disk: held-out bits counted",
        "disk: held-out bits matched, in range",
    }
    assert hint in result.notes


def test_one_wrong_count_row_alone_does_not_carry_the_stale_hint(
    scene: tuple[ControlTruth, ControlFinding],
) -> None:
    # Property: the hint says the whole record looks old, so one failing
    # row among the four is reported without it.
    truth, found = scene
    bad = dataclasses.replace(
        found,
        wire=dataclasses.replace(
            found.wire, held_out_bits=found.wire.held_out_bits + 8
        ),
    )
    assert stale_hint("control", "send or seal") not in (
        control_result(truth, bad, _text(bad)).notes
    )
