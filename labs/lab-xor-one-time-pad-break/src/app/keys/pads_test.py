"""Checks for drawing the pads."""

from __future__ import annotations

import pytest

from app.errors import KeyStoreError
from app.keys.pads import PAD_NAMES, draw_pads
from app.keys.scenario import Scenario
from app.tuning import DISK_PAD_BYTES, MESSAGE_LONGEST, STRICT_PAD_BYTES
from app.xor.periodicity import smallest_period


def _pattern(size: int) -> bytes:
    """A stand-in for entropy: a ramp that never repeats within 251 bytes."""
    return bytes(i % 251 for i in range(size))


def test_pads_have_the_stated_names_and_sizes() -> None:
    # Property: five pads, each sized by its use, drawn only through `entropy`.
    sizes: list[int] = []

    def entropy(size: int) -> bytes:
        """Records the request and answers with the ramp."""
        sizes.append(size)
        return _pattern(size)

    pads = draw_pads(Scenario(seed=1, repeat_length=12), entropy=entropy)
    assert tuple(pads) == PAD_NAMES
    assert {name: len(pad) for name, pad in pads.items()} == {
        "otp-wire": STRICT_PAD_BYTES,
        "otp-disk": DISK_PAD_BYTES,
        "restart-wire": MESSAGE_LONGEST,
        "snapshot-disk": DISK_PAD_BYTES,
        "repeat-disk": 12,
    }
    # No other source of randomness is consulted.
    assert sorted(sizes) == sorted(len(p) for p in pads.values())


def test_repeating_key_is_redrawn_until_it_has_no_shorter_period() -> None:
    # Property: a key of length L whose period is below L is drawn again.
    answers = iter([b"abab", b"abcd"])

    def entropy(size: int) -> bytes:
        """Gives a self-repeating key first, a proper one second."""
        return next(answers) if size == 4 else _pattern(size)

    pads = draw_pads(Scenario(seed=1, repeat_length=4), entropy=entropy)
    assert pads["repeat-disk"] == b"abcd"
    assert smallest_period(pads["repeat-disk"]) == 4


def test_a_source_that_only_gives_periodic_keys_is_refused() -> None:
    # Property: the redraw is bounded; a broken source ends in a KeyStoreError.
    def entropy(size: int) -> bytes:
        """Answers every short-key request with a key of period 2."""
        return b"abab" if size == 4 else _pattern(size)

    with pytest.raises(KeyStoreError, match="short key"):
        draw_pads(Scenario(seed=1, repeat_length=4), entropy=entropy)


def test_default_entropy_gives_fresh_pads_each_time() -> None:
    # Property: the OS source never repeats a pad between two draws.
    first = draw_pads(Scenario(seed=1, repeat_length=16))
    second = draw_pads(Scenario(seed=1, repeat_length=16))
    assert first["otp-wire"] != second["otp-wire"]
