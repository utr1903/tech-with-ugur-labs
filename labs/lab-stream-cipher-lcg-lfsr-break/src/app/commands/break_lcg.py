"""Steps 1 and 2 of the lecture, `make break-lcg` and `make break-lcg-secret`.

Eve rebuilds the LCG from the header of the first captured message:
the keystream under it is a run of states rho_{q+1}, rho_{q+2}, ...;
their differences give alpha (and, with a secret modulus, a gcd gives
mu first); stepping back gives rho_0, and with it every message.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.attacks.known import whole_words
from app.attacks.lcg_solve import (
    LcgSolution,
    differences,
    recover_modulus,
    rewind_lcg,
    solve_parameters,
)
from app.attacks.wire_break import nothing_found, read_with
from app.commands.break_wire import finish, first_known, show_known
from app.commands.render import labelled, table
from app.generators.lcg import MAX_MODULUS
from app.logging_setup import Logger
from app.net.format import HEADER
from app.output import write_line
from app.settings import Settings
from app.tuning import COFACTOR_CAP, MIN_PUBLIC_WORDS

# What the key is, per session: its size and the numbers it holds.
_KEY_LINES = {
    "lcg": "key: 96 bits (alpha, beta, rho_0)",
    "lcg-secret": "key: 128 bits (mu, alpha, beta, rho_0)",
}


def show_words(first: int, words: Sequence[int]) -> None:
    """Writes each whole word as the state it is, with the next difference."""
    write_line(
        f"Whole keystream words: {len(words)}, keystream words {first} to "
        f"{first + len(words) - 1}, i.e. the states rho_{first + 1} to "
        f"rho_{first + len(words)}"
    )
    # Delta_i = rho_{i+1} - rho_i as an integer; the last word has no next.
    deltas = [*map(str, differences(words)), ""]
    table(
        ("state", "decimal", "hex", "Delta to the next"),
        [
            (f"rho_{first + 1 + i}", str(w), f"0x{w:08x}", d)
            for i, (w, d) in enumerate(zip(words, deltas, strict=True))
        ],
    )


def _show_solution(solution: LcgSolution, first: int, modulus: str) -> None:
    """Writes alpha, beta and, when there is a choice, how many alpha fit."""
    labelled("alpha", str(solution.multiplier))
    # beta = (rho_{q+2} - alpha * rho_{q+1}) mod mu, from the first two words.
    labelled(
        "beta",
        f"(rho_{first + 2} - alpha * rho_{first + 1}) mod {modulus} = "
        f"{solution.increment}",
    )
    # Only worth saying when the congruence left a choice.
    if solution.multipliers > 1:
        write_line(
            f"  {solution.multipliers} multipliers fit this congruence; all of "
            "them generate the same keystream"
        )


def _public(first: int, words: Sequence[int]) -> LcgSolution | None:
    """Solves alpha and beta modulo 2^32 from three words; the rest are the check."""
    write_line(
        f"Solving Delta_1 = alpha * Delta_0 (mod 2^32) from the first "
        f"{MIN_PUBLIC_WORDS} words"
    )
    solution = solve_parameters(words[:MIN_PUBLIC_WORDS], MAX_MODULUS)
    if solution is None:
        labelled("alpha", "no solution")
        return None
    # Under the public modulus Delta_0 is odd for alice's keys, so alpha
    # is unique; any other count (all words equal, say) leaves alpha open
    # and no generator is accepted.
    if solution.multipliers != 1:
        labelled(
            "alpha",
            f"{solution.multipliers} multipliers fit Delta_1 = alpha * Delta_0 "
            "(mod 2^32): alpha is not determined",
        )
        return None
    _show_solution(solution, first, "2^32")
    # rho_{i+1} = (alpha * rho_i + beta) mod 2^32, stepped from the first
    # word; the words not used to solve are compared with what it gives.
    states = [words[0]]
    for _ in words[1:]:
        states.append(
            (solution.multiplier * states[-1] + solution.increment) % MAX_MODULUS
        )
    rest = list(zip(states, words, strict=True))[MIN_PUBLIC_WORDS:]
    matched = sum(s == w for s, w in rest)
    labelled("check", f"{matched} of {len(rest)} other header words follow from them")
    return solution if matched == len(rest) else None


def _secret(first: int, words: Sequence[int]) -> LcgSolution | None:
    """Finds mu by a gcd of terms, then solves every difference at once."""
    write_line("Secret modulus: gcd of the terms Delta_i * Delta_{i+2} - Delta_{i+1}^2")
    trace = recover_modulus(words)
    labelled("terms", str(trace.terms))
    labelled("gcd", str(trace.gcd))
    if trace.modulus is None:
        labelled(
            "mu",
            "no divisor of the gcd between 2^31 and 2^32 was accepted "
            f"(at most {COFACTOR_CAP} cofactors are tried)",
        )
        return None
    mu = trace.modulus
    labelled("mu", f"{mu} (0x{mu:08x}), the largest divisor that fits every word")
    labelled("cofactor", f"gcd / mu = {trace.gcd // mu}")
    write_line(
        f"Solving Delta_{{i+1}} = alpha * Delta_i (mod mu) for all "
        f"{len(words) - 2} pairs of consecutive differences at once"
    )
    solution = solve_parameters(words, mu)
    # recover_modulus accepted mu only because this has a solution.
    if solution is not None:
        _show_solution(solution, first, "mu")
    return solution


def _break(session: str, settings: Settings, log: Logger) -> None:
    """Runs one LCG break end to end and leaves its finding."""
    frames, z = first_known(settings, session)
    show_known(session, frames[0], z)
    first, words = whole_words(z, frames[0].offset)
    show_words(first, words)
    if session == "lcg-secret":
        solution = _secret(first, words)
    else:
        solution = _public(first, words)
    if solution is None:
        found = nothing_found(frames, session=session, known_bytes=len(HEADER))
        finish(session, found, _KEY_LINES[session], settings, log)
        return
    # rho_i = alpha^-1 * (rho_{i+1} - beta) mod mu, first + 1 times.
    key = rewind_lcg(solution, words[0], first)
    steps = "1 step" if first == 0 else f"{first + 1} steps"
    labelled("rho_0", f"{key.start}, {steps} back from rho_{first + 1}")
    finding = read_with(
        key,
        frames,
        HEADER,
        session=session,
        known_bytes=len(HEADER),
        multipliers=solution.multipliers,
    )
    finish(session, finding, _KEY_LINES[session], settings, log)


def break_lcg_target(settings: Settings, log: Logger) -> None:
    """Step 1: the LCG with the public modulus 2^32."""
    _break("lcg", settings, log)


def break_lcg_secret_target(settings: Settings, log: Logger) -> None:
    """Step 2: the LCG with a secret modulus."""
    _break("lcg-secret", settings, log)
