"""Step 4 of the lecture: what `make break-disk` shows of the solve at the tail.

The generator Eve solved on the image's last bytes, printed as the
lecture writes it: for the LCG the gcd, mu, alpha and beta; for the LFSR
the length, taps and T(X) from Berlekamp-Massey, with the rule that
accepted or refused the register; then the key's size next to the known
bytes it took.
"""

from __future__ import annotations

import textwrap

from app.attacks.disk_solve import TailSolve
from app.commands.render import LABEL_WIDTH, labelled
from app.generators.lfsr import LfsrKey
from app.output import write_line
from app.tuning import BM_MARGIN_BITS, COFACTOR_CAP

# Width a long list of taps is wrapped to, so it stays readable.
_WRAP = 64

# What the key is, per family: its size and the numbers it holds.
_KEY_LINES = {
    "lcg": "key: 128 bits (mu, alpha, beta, rho_0)",
    "lfsr": "key: 2L = {bits} bits (taps and state)",
}


def _wrapped(label: str, text: str) -> None:
    """Writes `text` under `label`, continuing on aligned lines."""
    lines = textwrap.wrap(text, _WRAP)
    labelled(label, lines[0])
    for line in lines[1:]:
        write_line("  " + " " * LABEL_WIDTH + line)


def _show_lcg(solved: TailSolve) -> None:
    """Writes the gcd, mu, alpha and beta found from the tail's words."""
    first = solved.offset // 4
    words = len(solved.tail) // 4
    write_line(
        f"Secret modulus, from {words} whole words (keystream words {first} to "
        f"{first + words - 1}): gcd of Delta_i * Delta_{{i+2}} - Delta_{{i+1}}^2"
    )
    trace = solved.trace
    if trace is None:
        return
    labelled("terms", str(trace.terms))
    labelled("gcd", str(trace.gcd))
    if trace.modulus is None:
        labelled(
            "mu",
            "no divisor of the gcd between 2^31 and 2^32 was accepted "
            f"(at most {COFACTOR_CAP} cofactors are tried)",
        )
        return
    mu = trace.modulus
    labelled("mu", f"{mu} (0x{mu:08x}), the largest divisor that fits every word")
    labelled("cofactor", f"gcd / mu = {trace.gcd // mu}")
    solution = solved.solution
    if solution is None:
        return
    labelled("alpha", str(solution.multiplier))
    # beta = (rho_{q+2} - alpha * rho_{q+1}) mod mu, from the first two words.
    labelled(
        "beta",
        f"(rho_{first + 2} - alpha * rho_{first + 1}) mod mu = {solution.increment}",
    )
    if solution.multipliers > 1:
        write_line(
            f"  {solution.multipliers} multipliers fit this congruence; all of "
            "them generate the same keystream"
        )


def _show_lfsr(solved: TailSolve) -> None:
    """Writes L, the taps, T(X) and the rule that accepted or refused them."""
    fit = solved.fit
    if fit is None:
        return
    register = fit.register
    length = register.length
    write_line(f"Berlekamp-Massey on the tail's {fit.known_bits} known bits")
    needed = 2 * length + BM_MARGIN_BITS
    if not fit.accepted:
        write_line(
            f"Not accepted: the register found has length {length}, which needs "
            f"2L + {BM_MARGIN_BITS} = {needed} known bits; {fit.known_bits} were known"
        )
        if needed <= fit.known_bits:
            write_line("  it has no tap at X^L, so it cannot be run backwards")
        return
    labelled("L", str(length))
    # tau_j = 1 for these j in 1..L; tau_0 = 1 always.
    taps = [str(j) for j in range(1, length + 1) if register.polynomial >> j & 1]
    _wrapped("taps", "j = " + ", ".join(taps))
    powers = [j for j in range(length, -1, -1) if register.polynomial >> j & 1]
    names = {0: "1", 1: "X"}
    _wrapped("T(X)", " + ".join(names.get(j, f"X^{j}") for j in powers))
    labelled(
        "accepted",
        f"2L + {BM_MARGIN_BITS} = {needed} <= {fit.known_bits} known bits, "
        "and tau_L = 1",
    )


def show_solved(solved: TailSolve) -> None:
    """Writes the generator Eve solved at the tail, or why none was accepted."""
    if solved.family == "lcg":
        _show_lcg(solved)
    else:
        _show_lfsr(solved)
    if solved.key is None:
        write_line("No generator was accepted: nothing decrypted")
        return
    # An LFSR key is its taps and its state, L bits each.
    bits = 2 * solved.key.length if isinstance(solved.key, LfsrKey) else 0
    write_line(
        _KEY_LINES[solved.family].format(bits=bits)
        + f"; known keystream used: {len(solved.tail)} bytes at the end of the image"
    )
