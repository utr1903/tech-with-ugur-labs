"""Checks for comparing a wire finding with the key and alice's sent record."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from app.generators.lcg import LcgKey
from app.keys.conftest import make_entropy
from app.keys.draw import draw_lcg_public, draw_lcg_secret, draw_lfsr
from app.logging_setup import Logger
from app.tuning import LFSR_LENGTHS, PREDICTED_BYTES
from app.verify.key_checks import NO_GENERATOR, shared_factor
from app.verify.key_checks_test import shared_factor_key
from app.verify.report import Check, stale_hint
from app.verify.scenes_sample_test import equivalent_lcg, wire_scene
from app.verify.wire import wire_result


def _failed(checks: tuple[Check, ...]) -> set[str]:
    """The names of the rows that did not match."""
    return {check.name for check in checks if not check.passed}


@pytest.mark.parametrize("start", [0, 1, 2_075])
def test_an_honest_public_modulus_break_matches_every_row(
    start: int, tmp_path: Path, log: Logger
) -> None:
    # Property: at any start, aligned or not, Eve's real finding matches
    # the keystream, alpha, beta, rho_0, all messages and the prediction.
    key = draw_lcg_public(make_entropy(f"wire-{start}"))
    truth, found = wire_scene(tmp_path, "lcg", key, log, start=start)
    result = wire_result("lcg", truth, found)
    assert [c.name for c in result.checks] == [
        f"keystream bytes 0..{truth.used + PREDICTED_BYTES - 1}",
        "multiplier alpha",
        "increment beta",
        "start rho_0",
        "messages",
        f"prediction, bytes {truth.used}..{truth.used + PREDICTED_BYTES - 1}",
    ]
    assert _failed(result.checks) == set()
    assert result.notes == ()


@pytest.mark.parametrize("length", LFSR_LENGTHS)
def test_an_honest_lfsr_break_matches_every_row(
    length: int, tmp_path: Path, log: Logger
) -> None:
    # Property: L, taps, state, keystream, messages and prediction match.
    key = draw_lfsr(length, make_entropy(f"wire-lfsr-{length}"))
    truth, found = wire_scene(tmp_path, "lfsr", key, log, start=3)
    assert _failed(wire_result("lfsr", truth, found).checks) == set()


def test_a_shared_factor_key_matches_with_any_multiplier_of_the_class(
    tmp_path: Path, log: Logger
) -> None:
    # Property: with g = 6 Eve's real finding matches, and so does the same
    # finding holding alpha + mu/g; alpha + 1 fails its row and the keystream.
    key = shared_factor_key()
    truth, found = wire_scene(tmp_path, "lcg-secret", key, log, start=2)
    assert found.multipliers == shared_factor(key) == 6
    assert _failed(wire_result("lcg-secret", truth, found).checks) == set()
    assert isinstance(found.key, LcgKey)
    other = equivalent_lcg(found.key, found.key.multiplier + key.modulus // 6)
    moved = dataclasses.replace(found, key=other)
    assert _failed(wire_result("lcg-secret", truth, moved).checks) == set()
    wrong = dataclasses.replace(
        found, key=dataclasses.replace(found.key, multiplier=found.key.multiplier + 1)
    )
    span = truth.used + PREDICTED_BYTES
    assert _failed(wire_result("lcg-secret", truth, wrong).checks) == {
        "multiplier alpha mod mu/g",
        f"keystream bytes 0..{span - 1}",
    }


def test_one_flipped_byte_fails_only_its_own_row(tmp_path: Path, log: Logger) -> None:
    # Property: a message byte fails "messages", a predicted byte fails the
    # prediction, a wrong count of multipliers fails that row; nothing else.
    key = draw_lcg_secret(make_entropy("flips"))
    truth, found = wire_scene(tmp_path, "lcg-secret", key, log)
    flipped = (bytes([found.messages[3][0] ^ 1]) + found.messages[3][1:],)
    bad_message = dataclasses.replace(
        found, messages=found.messages[:3] + flipped + found.messages[4:]
    )
    result = wire_result("lcg-secret", truth, bad_message)
    assert _failed(result.checks) == {"messages"}
    assert result.notes == ()
    assert [c.found for c in result.checks if c.name == "messages"] == ["7 of 8"]
    bad_prediction = dataclasses.replace(
        found, predicted=bytes([found.predicted[0] ^ 0x80]) + found.predicted[1:]
    )
    failed = _failed(wire_result("lcg-secret", truth, bad_prediction).checks)
    assert len(failed) == 1 and failed.pop().startswith("prediction")
    count = dataclasses.replace(found, multipliers=found.multipliers + 1)
    failed = _failed(wire_result("lcg-secret", truth, count).checks)
    assert failed == {"multipliers = gcd(Delta_0, mu)"}


def test_a_finding_from_an_earlier_session_fails_its_session_rows(
    tmp_path: Path, log: Logger
) -> None:
    # Property: the same key but a later send: the key rows match, the
    # messages and the prediction do not, and the hint names the break.
    key = draw_lcg_public(make_entropy("stale"))
    first, found = wire_scene(tmp_path / "a", "lcg", key, log)
    later, _ = wire_scene(tmp_path / "b", "lcg", key, log, start=first.used)
    result = wire_result("lcg", later, found)
    assert {n.split(",")[0] for n in _failed(result.checks)} == {
        "messages",
        "prediction",
    }
    assert result.notes == (stale_hint("lcg", "send"),)


def test_a_record_of_no_messages_is_not_a_match(tmp_path: Path, log: Logger) -> None:
    # Property: "0 of 0" is not agreement; the row says nothing was sent.
    key = draw_lcg_public(make_entropy("empty"))
    truth, found = wire_scene(tmp_path, "lcg", key, log)
    empty = dataclasses.replace(
        truth, sent=dataclasses.replace(truth.sent, messages=())
    )
    rows = [c for c in wire_result("lcg", empty, found).checks if c.name == "messages"]
    assert [(r.expected, r.passed) for r in rows] == [("nothing was sent", False)]


def test_a_finding_without_a_generator_fails_every_row(
    tmp_path: Path, log: Logger
) -> None:
    # Property: key None matches nothing; every row says so.
    key = draw_lfsr(61, make_entropy("none"))
    truth, found = wire_scene(tmp_path, "lfsr", key, log)
    empty = dataclasses.replace(
        found, key=None, multipliers=0, messages=(), predicted=b""
    )
    result = wire_result("lfsr", truth, empty)
    assert all(not c.passed and c.found == NO_GENERATOR for c in result.checks)
    assert result.notes == (stale_hint("lfsr", "send"),)
