"""Checks that the figures' data is the hand examples, from the lab's XOR."""

from __future__ import annotations

import pytest

from app.errors import CipherError
from app.figures.examples import (
    BYTE_PAIR,
    CRIB,
    CYCLE_KEY,
    CYCLE_TEXT,
    OTP_MESSAGE,
    OTP_PAD,
    REUSE_M1,
    REUSE_M2,
    REUSE_PAD,
    crib_rows,
    cycle_rows,
    reuse_rows,
    xor_rows,
)
from app.xor.core import xor_bytes


def test_one_byte_matches_the_post() -> None:
    # Property: w XOR n = 0x19.
    rows = xor_rows(*BYTE_PAIR)
    assert (rows.plaintext[0], rows.keystream[0], rows.ciphertext[0]) == (
        0x77,
        0x6E,
        0x19,
    )


def test_the_pad_turns_the_message_into_readable_text() -> None:
    # Property: the published vector, whose ciphertext happens to read as text.
    rows = xor_rows(OTP_MESSAGE, OTP_PAD)
    assert rows.ciphertext.hex() == "746865206b696420646f6e277420706c6179"
    assert rows.ciphertext == b"the kid don't play"


def test_reused_pad_cancels() -> None:
    # Property: c_1 XOR c_2 = m_1 XOR m_2, with the post's bytes.
    r = reuse_rows(REUSE_M1, REUSE_M2, REUSE_PAD)
    assert (r.c1.hex(), r.c2.hex()) == ("4b3f31fe68", "523531f073")
    assert r.c_xor == r.m_xor == bytes.fromhex("190a000e1b")


def test_dragging_go_matches_the_post() -> None:
    # Property: "go" over c_1 XOR c_2 reveals ~e, mo, ga, it; only it is m_2's.
    r = reuse_rows(REUSE_M1, REUSE_M2, REUSE_PAD)
    rows = crib_rows(r.c_xor, CRIB, REUSE_M2)
    assert [x.offset for x in rows] == [0, 1, 2, 3]
    assert [x.revealed for x in rows] == [b"~e", b"mo", b"ga", b"it"]
    assert [x.true for x in rows] == [False, False, False, True]
    assert all(x.window == r.c_xor[x.offset : x.offset + 2] for x in rows)


def test_cycled_key_matches_the_published_vector() -> None:
    # Property: Burning 'em under ICE begins 0b 36 37 27; the key restarts.
    r = cycle_rows(CYCLE_TEXT, CYCLE_KEY)
    assert r.ciphertext[:4].hex() == "0b363727"
    assert r.keystream == (CYCLE_KEY * 4)[: len(CYCLE_TEXT)]
    assert r.positions == tuple(i % 3 for i in range(len(CYCLE_TEXT)))
    assert r.ciphertext == xor_bytes(r.plaintext, r.keystream)


def test_xor_rows_refuse_unequal_lengths() -> None:
    # Property: a pad shorter than the message is refused, not cut.
    with pytest.raises(CipherError):
        xor_rows(b"ab", b"a")
