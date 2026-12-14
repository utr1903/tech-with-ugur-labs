"""Lecture step: the linear feedback shift register (LFSR).

The recurrence is sigma_{i+L} = XOR_{j=1..L} tau_j * sigma_{i+L-j}. The
key is the length L, the connection polynomial T(X) = 1 + tau_1 X + ...
+ tau_L X^L (an int, bit j = tau_j) and the state sigma_0 .. sigma_{L-1}.
Keystream bit i is sigma_i; bits are packed into bytes most significant
bit first.

Window convention, used everywhere: the window W_i is the int
sum_{r=0..L-1} sigma_{i+r} * 2^(L-1-r), so the next output bit
sigma_i is its top bit and sigma_{i+L-j} sits at bit j-1. Forwards the
new bit is parity(W & (T >> 1)) and
W_{i+1} = ((W << 1) & (2^L - 1)) | new. Backwards (possible because
tau_L = 1) the recovered bit is parity(W & (T & (2^L - 1))) and
W_{i-1} = (W >> 1) | (bit << (L - 1)).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.errors import CipherError


@dataclass(frozen=True)
class LfsrKey:
    """The secret of an LFSR: length, taps and the first L keystream bits."""

    length: int  # L
    polynomial: int  # T(X): bit j = tau_j, bit 0 = 1, bit L = 1
    state: int  # the window sigma_0..sigma_{L-1}, sigma_0 the most significant

    def __post_init__(self) -> None:
        """Refuses a key that is not a register of length L."""
        if self.length < 1:
            raise CipherError(f"the length must be at least 1, not {self.length}")
        # T(X) has degree exactly L and constant term 1.
        if self.polynomial.bit_length() != self.length + 1 or self.polynomial & 1 == 0:
            raise CipherError(f"{self.polynomial:b} is not a polynomial of degree L")
        if not 0 <= self.state < 1 << self.length:
            raise CipherError(f"the state {self.state} does not fit {self.length} bits")


def lfsr_next(key: LfsrKey, window: int) -> int:
    """Returns W_{i+1} from W_i."""
    # new = sigma_{i+L} = XOR_j tau_j sigma_{i+L-j}: one AND and a parity.
    new = (window & (key.polynomial >> 1)).bit_count() & 1
    return ((window << 1) & ((1 << key.length) - 1)) | new


def lfsr_previous(key: LfsrKey, window: int) -> int:
    """Returns W_{i-1} from W_i (this needs tau_L = 1)."""
    mask = (1 << key.length) - 1
    # tau_L sigma_{i-1} = sigma_{i+L-1} XOR XOR_{j<L} tau_j sigma_{i+L-1-j}.
    bit = (window & (key.polynomial & mask)).bit_count() & 1
    return (window >> 1) | (bit << (key.length - 1))


def _bit_list(key: LfsrKey, first: int, count: int) -> bytearray:
    """Returns bits sigma_first .. sigma_{first+count-1}, one 0/1 byte each."""
    if first < 0 or count < 0:
        raise CipherError(f"cannot take {count} bits from position {first}")
    taps = key.polynomial >> 1
    mask = (1 << key.length) - 1
    top = key.length - 1
    window = key.state
    out = bytearray()
    # Plain int steps (see lfsr_next, inlined): sigma_i is the top bit of
    # W_i. Appending to a bytearray keeps every step constant-time.
    for i in range(first + count):
        if i >= first:
            out.append(window >> top)
        window = ((window << 1) & mask) | ((window & taps).bit_count() & 1)
    return out


def lfsr_bits(key: LfsrKey, first: int, count: int) -> tuple[int, ...]:
    """Returns keystream bits first .. first+count-1."""
    return tuple(_bit_list(key, first, count))


def lfsr_bytes(key: LfsrKey, offset: int, length: int) -> bytes:
    """Returns keystream bytes offset .. offset+length-1, bit 0 most significant."""
    if offset < 0 or length < 0:
        raise CipherError(f"cannot take {length} bytes from position {offset}")
    bits = _bit_list(key, 8 * offset, 8 * length)
    # Pack eight bits at a time: byte = b_0*128 + b_1*64 + ... + b_7.
    out = bytearray()
    for start in range(0, len(bits), 8):
        value = 0
        for bit in bits[start : start + 8]:
            value = (value << 1) | bit
        out.append(value)
    return bytes(out)


def lfsr_period(polynomial: int) -> int:
    """Returns the steps until the window 1 comes back (small L only)."""
    key = LfsrKey(polynomial.bit_length() - 1, polynomial, 1)
    window = lfsr_next(key, 1)
    steps = 1
    # tau_L = 1 makes the step a permutation, so the window returns.
    while window != 1:
        window = lfsr_next(key, window)
        steps += 1
    return steps
