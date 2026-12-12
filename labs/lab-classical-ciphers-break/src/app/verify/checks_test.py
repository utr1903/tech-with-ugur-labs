"""Checks for the comparison of Eve's findings with the truth."""

from __future__ import annotations

import dataclasses

from app.attacks.findings import Finding
from app.keys.generate import KeySet, generate_keys
from app.keys.store import Sent
from app.tuning import MIN_SUBSTITUTION_ACCURACY
from app.vault.sectors import SECTOR, seal
from app.verify.checks import (
    Check,
    accuracy,
    check_control,
    check_disk,
    check_network,
)

_SENT = Sent("vigenere", ("HELLOWORLD", "ATTACKATDAWN"), (3, 1, 4))
_RIGHT = Finding("vigenere", (3, 1, 4), ("HELLOWORLD", "ATTACKATDAWN"), True)


def _archive() -> bytes:
    """A stand-in archive of two whole sectors."""
    return bytes(range(256)) * (2 * SECTOR // 256)


def _disk_case() -> tuple[KeySet, bytes, bytes, Finding]:
    """Keys, an archive, its shift image and Eve's correct disk finding."""
    keys = generate_keys(2)
    archive = _archive()
    image = seal(archive, cipher="shift", key=(keys.disk_shift,))
    return keys, archive, image, Finding("disk-shift", (keys.disk_shift,), (), True)


def test_accuracy_counts_matching_positions() -> None:
    # Property: accuracy is the share of positions where the texts agree.
    assert accuracy("ABCD", "ABCE") == 0.75


def test_accuracy_counts_missing_letters_as_errors() -> None:
    # Property: a recovered text of the wrong length cannot score full marks.
    assert accuracy("ABC", "ABCD") == 0.75
    assert accuracy("ABCDE", "ABCD") == 0.8


def test_check_network_passes_on_right_key_and_text() -> None:
    # Property: the right key with identical plaintexts passes at minimum 1.0.
    result = check_network(_SENT, _RIGHT, minimum=1.0)
    assert result == Check("vigenere-network", True, result.detail)
    assert "100.0%" in result.detail


def test_check_network_fails_on_wrong_key_even_if_text_matches() -> None:
    # Property: at minimum 1.0 the key must be equal, whatever the text says.
    wrong = dataclasses.replace(_RIGHT, key=(3, 1, 5))
    result = check_network(_SENT, wrong, minimum=1.0)
    assert not result.passed
    assert "key differs" in result.detail


def test_check_network_fails_on_wrong_text_even_if_key_matches() -> None:
    # Property: the right key with a damaged plaintext still fails at 1.0.
    wrong = dataclasses.replace(_RIGHT, plaintexts=("HELLOWORLX", "ATTACKATDAWN"))
    assert not check_network(_SENT, wrong, minimum=1.0).passed


def test_check_network_substitution_ignores_the_key() -> None:
    # Property: below 1.0 only accuracy counts, so an unknown key letter is fine.
    sent = Sent("substitution", ("A" * 100,), tuple(range(26)))
    almost = Finding(
        "substitution", tuple(reversed(range(26))), ("A" * 99 + "B",), True
    )
    assert check_network(sent, almost, minimum=MIN_SUBSTITUTION_ACCURACY).passed
    poor = dataclasses.replace(almost, plaintexts=("A" * 90 + "B" * 10,))
    assert not check_network(sent, poor, minimum=MIN_SUBSTITUTION_ACCURACY).passed


def test_check_network_never_prints_the_key() -> None:
    # Property: the detail names no key digits, only whether they matched.
    detail = check_network(_SENT, _RIGHT, minimum=1.0).detail
    assert "3, 1, 4" not in detail
    assert "(3" not in detail


def test_check_control_passes_when_the_guess_is_poor_and_unconfident() -> None:
    # Property: a low-accuracy, unconfident break of the pad is the expected outcome.
    sent = Sent("control", ("A" * 100,), (0,) * 100)
    guess = Finding("control", (1,) * 5, ("B" * 100,), False)
    assert check_control(sent, guess).passed


def test_check_control_fails_if_plaintext_was_recovered() -> None:
    # Property: recovering the pad's plaintext is a failure of the control.
    sent = Sent("control", ("A" * 100,), (0,) * 100)
    cracked = Finding("control", (0,) * 100, ("A" * 100,), False)
    assert not check_control(sent, cracked).passed


def test_check_control_fails_when_eve_is_confident() -> None:
    # Property: even a wrong answer must not be claimed with confidence.
    sent = Sent("control", ("A" * 100,), (0,) * 100)
    boastful = Finding("control", (1,), ("B" * 100,), True)
    result = check_control(sent, boastful)
    assert not result.passed
    assert "not confident" not in result.detail


def test_check_disk_passes_on_right_key_confirmed_and_archive() -> None:
    # Property: right key, ustar confirmed and an archive that unseals pass.
    keys, archive, image, finding = _disk_case()
    assert check_disk("disk-shift", finding, keys, image, archive).passed


def test_check_disk_fails_when_unconfirmed() -> None:
    # Property: a finding that is not confirmed fails even with the right key.
    keys, archive, image, finding = _disk_case()
    unconfirmed = dataclasses.replace(finding, confident=False)
    result = check_disk("disk-shift", unconfirmed, keys, image, archive)
    assert not result.passed
    assert "not confirmed" in result.detail


def test_check_disk_fails_on_wrong_key() -> None:
    # Property: a different key fails, and unsealing with it is reported as wrong.
    keys, archive, image, finding = _disk_case()
    wrong = dataclasses.replace(finding, key=((keys.disk_shift + 1) % 256,))
    assert not check_disk("disk-shift", wrong, keys, image, archive).passed


def test_check_disk_fails_on_an_unusable_key_without_crashing() -> None:
    # Property: a key Eve could not have found (empty) is a FAIL, not an exception.
    keys, archive, image, finding = _disk_case()
    empty = dataclasses.replace(finding, key=())
    assert not check_disk("disk-shift", empty, keys, image, archive).passed


def test_check_control_fails_on_an_empty_finding() -> None:
    # Property: doing nothing is not a successful failed attack.
    sent = Sent("control", ("A" * 100,), (0,) * 100)
    result = check_control(sent, Finding("control", (), (), False))
    assert not result.passed
    assert "no guess" in result.detail


def test_check_control_fails_on_a_guess_of_the_wrong_length() -> None:
    # Property: a guess shorter than the message is not a full attempt.
    sent = Sent("control", ("A" * 100,), (0,) * 100)
    assert not check_control(sent, Finding("control", (), ("B" * 10,), False)).passed


def test_check_network_fails_when_a_message_is_missing_or_short() -> None:
    # Property: right letters in too few or too short messages still fail.
    sent = Sent("caesar", ("ABCD", "EFGH"), (1,))
    few = Finding("caesar", (1,), ("ABCD",), True)
    short = Finding("caesar", (1,), ("ABCD", "EFG"), True)
    assert not check_network(sent, few, minimum=1.0).passed
    assert not check_network(sent, short, minimum=1.0).passed
    assert not check_network(sent, few, minimum=MIN_SUBSTITUTION_ACCURACY).passed


def test_check_network_fails_on_an_empty_session() -> None:
    # Property: nothing sent and nothing recovered is not a pass.
    sent = Sent("caesar", (), (1,))
    assert not check_network(
        sent, Finding("caesar", (1,), (), True), minimum=1.0
    ).passed
