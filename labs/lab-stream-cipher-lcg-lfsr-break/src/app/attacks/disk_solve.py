"""Step 4 of the lecture: the generator solved from the zero tail of an image.

The last 1024 bytes of a sealed image are keystream (the archive under
them is zeros), so the wire solvers apply unchanged: the gcd rule and the
congruence for the LCG, Berlekamp-Massey for the LFSR. What is new is only
where the solved generator is positioned: at the tail, not at byte 0.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.arith.bits import to_bits
from app.attacks.known import tail_keystream, whole_words
from app.attacks.lcg_solve import (
    LcgSolution,
    ModulusTrace,
    recover_modulus,
    solve_parameters,
)
from app.attacks.lfsr_solve import LfsrFit, fit_register
from app.errors import AttackError
from app.generators.lcg import LcgKey, lcg_previous
from app.generators.lfsr import LfsrKey

# The generator families of a disk image.
FAMILIES = ("lcg", "lfsr")


@dataclass(frozen=True)
class TailSolve:
    """What solving at the tail produced, for the break and for the printout."""

    family: str
    offset: int  # keystream byte where the known tail starts
    tail: bytes  # the keystream bytes there: the image's last bytes
    key: LcgKey | LfsrKey | None  # positioned at the tail; None: nothing accepted
    multipliers: int  # 0 when nothing was accepted
    trace: ModulusTrace | None  # LCG only
    solution: LcgSolution | None  # LCG only
    fit: LfsrFit | None  # LFSR only


def _solve_lcg(offset: int, tail: bytes) -> TailSolve:
    """Solves the secret-modulus LCG from the tail's whole words."""
    first, words = whole_words(tail, offset)
    # mu from the gcd of the difference terms, then alpha and beta from
    # every pair of consecutive differences at once.
    trace = recover_modulus(words)
    solution = None if trace.modulus is None else solve_parameters(words, trace.modulus)
    if solution is None:
        return TailSolve("lcg", offset, tail, None, 0, trace, None, None)
    # Word `first` is rho_{first+1}; one step back gives rho_first, the
    # state "just before the tail", which is where the key is positioned.
    probe = LcgKey(solution.multiplier, solution.increment, solution.modulus, 0)
    key = LcgKey(
        solution.multiplier,
        solution.increment,
        solution.modulus,
        lcg_previous(probe, words[0]),
    )
    return TailSolve(
        "lcg", offset, tail, key, solution.multipliers, trace, solution, None
    )


def _solve_lfsr(offset: int, tail: bytes) -> TailSolve:
    """Solves the LFSR from the tail's bits."""
    bits = to_bits(tail)
    fit = fit_register(bits)
    if not fit.accepted:
        return TailSolve("lfsr", offset, tail, None, 0, None, None, fit)
    # The window at the tail's first bit is its first L bits, sigma_i at
    # the top: W_i = sigma_i * 2^(L-1) + ... + sigma_{i+L-1}.
    length = fit.register.length
    window = 0
    for bit in bits[:length]:
        window = (window << 1) | bit
    key = LfsrKey(length, fit.register.polynomial, window)
    return TailSolve("lfsr", offset, tail, key, 1, None, None, fit)


def solve_tail(image: bytes, family: str) -> TailSolve:
    """Solves the generator of `family` from the end of `image`."""
    if family not in FAMILIES:
        raise AttackError(f"unknown generator family {family!r}, use one of {FAMILIES}")
    offset, tail = tail_keystream(image)
    if family == "lcg":
        return _solve_lcg(offset, tail)
    return _solve_lfsr(offset, tail)
