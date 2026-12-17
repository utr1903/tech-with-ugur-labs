"""The hand examples the figures draw, computed by the lab's own XOR.

The inputs are the post's and MATHS.md's worked examples: one byte, the
published one-time pad vector, two messages under one pad, the crib "go"
dragged over their XOR, and the published repeating-key vector. Every
byte a figure shows beyond these inputs comes from `xor_bytes` and
`xor_cycle`, never from typed values.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.xor.core import xor_bytes, xor_cycle

# w = 0x77 and n = 0x6e.
BYTE_PAIR = (b"w", b"n")
# The published vector the tests of xor/core.py pin.
OTP_MESSAGE = b"hit the bull's eye"
OTP_PAD = bytes.fromhex("1c0111001f010100061a024b53535009181c")
# Two messages under one pad (MATHS.md section 7).
REUSE_M1 = b"we go"
REUSE_M2 = b"no it"
REUSE_PAD = bytes.fromhex("3c5a119907")
# The crib dragged over their XOR (MATHS.md section 8).
CRIB = b"go"
# The start of the published repeating-key vector, under ICE (L = 3).
CYCLE_TEXT = b"Burning 'em"
CYCLE_KEY = b"ICE"


@dataclass(frozen=True)
class XorRows:
    """A message, the pad or key under it and the result, byte for byte."""

    plaintext: bytes
    keystream: bytes
    ciphertext: bytes


@dataclass(frozen=True)
class ReuseRows:
    """Two messages under one pad, and the XOR of both pairs."""

    m1: bytes
    m2: bytes
    pad: bytes
    c1: bytes
    c2: bytes
    c_xor: bytes  # c_1 XOR c_2, what Eve can compute
    m_xor: bytes  # m_1 XOR m_2, what it equals


@dataclass(frozen=True)
class CribRow:
    """The crib placed at one offset of c_1 XOR c_2, and what it reveals."""

    offset: int
    window: bytes  # (c_1 XOR c_2)[offset, offset + l)
    revealed: bytes  # window XOR crib
    true: bool  # revealed is m_2's own bytes there


@dataclass(frozen=True)
class CycleRows:
    """A message under a short key repeated; positions[i] is i mod L."""

    plaintext: bytes
    keystream: bytes
    ciphertext: bytes
    positions: tuple[int, ...]


def xor_rows(plaintext: bytes, keystream: bytes) -> XorRows:
    """Returns the three rows of c = m XOR k."""
    return XorRows(plaintext, keystream, xor_bytes(plaintext, keystream))


def reuse_rows(m1: bytes, m2: bytes, pad: bytes) -> ReuseRows:
    """Returns both messages under `pad` and the two XORs that agree."""
    c1, c2 = xor_bytes(m1, pad), xor_bytes(m2, pad)
    return ReuseRows(m1, m2, pad, c1, c2, xor_bytes(c1, c2), xor_bytes(m1, m2))


def crib_rows(c_xor: bytes, crib: bytes, m2: bytes) -> tuple[CribRow, ...]:
    """Returns the crib at every offset; `m2` only marks the true one."""
    # m_2[i, i+l) = (c_1 XOR c_2)[i, i+l) XOR w, if w sits at offset i of m_1.
    rows = []
    for offset in range(len(c_xor) - len(crib) + 1):
        window = c_xor[offset : offset + len(crib)]
        revealed = xor_bytes(window, crib)
        true = revealed == m2[offset : offset + len(crib)]
        rows.append(CribRow(offset, window, revealed, true))
    return tuple(rows)


def cycle_rows(text: bytes, key: bytes) -> CycleRows:
    """Returns `text` under `key` cycled, and the key byte at each position."""
    # XOR with zeros gives the cycled key itself, as the cipher uses it.
    keystream = xor_cycle(bytes(len(text)), key)
    positions = tuple(i % len(key) for i in range(len(text)))
    return CycleRows(text, keystream, xor_cycle(text, key), positions)
