"""Step 6 of the lecture: both solvers run on keystream known from one place.

The gcd rule with the congruence for the LCG and Berlekamp-Massey for
the LFSR, applied to the bytes known under the first header or under
the zero tail of an image. If either returns an accepted generator it
is positioned at keystream byte 0, so it can be run to any offset.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.arith.bits import to_bits
from app.attacks.known import whole_words
from app.attacks.lcg_solve import (
    LcgSolution,
    ModulusTrace,
    recover_modulus,
    rewind_lcg,
    solve_parameters,
)
from app.attacks.lfsr_solve import LfsrFit, fit_register, rewind_lfsr
from app.generators.lcg import MAX_MODULUS, LcgKey
from app.generators.lfsr import LfsrKey
from app.tuning import MIN_PUBLIC_WORDS


@dataclass(frozen=True)
class KnownSolve:
    """Both solvers on one run of known keystream."""

    bits: tuple[int, ...]
    modulus: ModulusTrace
    fit: LfsrFit
    key: LcgKey | LfsrKey | None  # the first generator accepted, at byte 0


@dataclass(frozen=True)
class PublicFit:
    """The public-modulus rule on some words: the solve, then its check."""

    solution: LcgSolution | None  # from the first three words; None: no alpha
    matched: int  # words after the first three that follow from it
    checked: int  # words after the first three

    @property
    def accepted(self) -> LcgSolution | None:
        """The solution if alpha is unique and every other word follows from it."""
        # A unique alpha is what the public modulus gives alice's keys.
        if self.solution is None or self.solution.multipliers != 1:
            return None
        return self.solution if self.matched == self.checked else None


def public_fit(words: Sequence[int]) -> PublicFit:
    """Solves alpha and beta modulo 2^32 from three words and checks the rest."""
    solution = solve_parameters(words[:MIN_PUBLIC_WORDS], MAX_MODULUS)
    rest = words[MIN_PUBLIC_WORDS:]
    if solution is None:
        return PublicFit(None, 0, len(rest))
    # rho_{i+1} = (alpha * rho_i + beta) mod 2^32, stepped from the first
    # word; the words not used to solve are compared with what it gives.
    states = [words[0]]
    for _ in words[1:]:
        states.append(
            (solution.multiplier * states[-1] + solution.increment) % MAX_MODULUS
        )
    matched = sum(s == w for s, w in zip(states[MIN_PUBLIC_WORDS:], rest, strict=True))
    return PublicFit(solution, matched, len(rest))


def solve_known(known: bytes, offset: int, *, public_modulus: bool) -> KnownSolve:
    """Runs the gcd rule and Berlekamp-Massey on keystream known from `offset`."""
    bits = to_bits(known)
    fit = fit_register(bits)
    first, words = whole_words(known, offset)
    # mu from the gcd of the difference terms, as on the disk and in step 2.
    modulus = recover_modulus(words)
    solution = (
        solve_parameters(words, modulus.modulus)
        if modulus.modulus is not None
        else None
    )
    # The wire also gets the public-modulus solve of step 1.
    if solution is None and public_modulus:
        solution = public_fit(words).accepted
    key: LcgKey | LfsrKey | None = None
    if fit.accepted:
        # The known bits start at keystream bit 8 * offset.
        key = rewind_lfsr(fit.register, bits, 8 * offset)
    elif solution is not None:
        key = rewind_lcg(solution, words[0], first)
    return KnownSolve(bits, modulus, fit, key)
