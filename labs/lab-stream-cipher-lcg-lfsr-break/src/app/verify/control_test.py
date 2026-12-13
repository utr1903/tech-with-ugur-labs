"""Checks for reading the control finding as a true account of both solvers."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from app.attacks.control_trace import ControlFinding
from app.attacks.findings_codec import encode
from app.logging_setup import Logger
from app.verify.control import KEY_ROW, control_result
from app.verify.report import Check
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


def test_the_real_trace_passes_and_its_numbers_are_printed(
    scene: tuple[ControlTruth, ControlFinding],
) -> None:
    # Property: counts in range and no key bytes in the file; the notes
    # carry what each solver returned next to "about n/2" for guessing.
    truth, found = scene
    result = control_result(truth, found, _text(found))
    assert [c.name for c in result.checks] == [
        "wire: held-out bits matched, in range",
        "disk: held-out bits matched, in range",
        KEY_ROW,
    ]
    assert _failed(result.checks) == set()
    bits = found.wire.held_out_bits
    assert (
        f"wire: held-out bits matched: {found.wire.held_out_matched} of {bits}; "
        f"guessing gives about {bits // 2}"
    ) in result.notes
    assert any(n.startswith("disk: LFSR register accepted: ") for n in result.notes)
    assert any(n.startswith("wire: modulus from the gcd rule: ") for n in result.notes)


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
    assert [c.found for c in control_result(truth, found, piece).checks][
        -1
    ] == "1 of 50"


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
