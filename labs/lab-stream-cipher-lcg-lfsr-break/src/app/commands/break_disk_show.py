"""Step 4 of the lecture: what `make break-disk` shows about one image.

The pieces of the printout, in order: the image and the public fact Eve
relies on, the generator solved at the tail, the walk backwards with a few
sample sectors, and what the decrypted archive says about itself.
"""

from __future__ import annotations

import textwrap

from app.attacks.disk_break import ImageFinding
from app.attacks.disk_solve import TailSolve
from app.commands.break_wire import hex_lines
from app.commands.render import LABEL_WIDTH, as_text, labelled, preview
from app.generators.lcg import LcgKey
from app.generators.lfsr import LfsrKey
from app.output import write_line
from app.tuning import BM_MARGIN_BITS, COFACTOR_CAP, ZERO_TAIL_BYTES
from app.vault.sectors import SECTOR

# Bytes of the tail printed as a sample of the keystream read there.
_TAIL_PREVIEW = 32

# Width a long list of taps is wrapped to, so it stays readable.
_WRAP = 64

# What the key is, per family: its size and the numbers it holds.
_KEY_LINES = {
    "lcg": "key: 128 bits (mu, alpha, beta, rho_0)",
    "lfsr": "key: 2L = {bits} bits (taps and state)",
}

# The step back in plain text, as the lecture writes it.
_REVERSE = {
    "lcg": "rho_i = alpha^-1 * (rho_{i+1} - beta) mod mu, one step per word",
    "lfsr": (
        "sigma_i = sigma_{i+L} XOR (XOR over j = 1..L-1 of tau_j * "
        "sigma_{i+L-j}), one step per bit"
    ),
}


def show_public_fact(name: str, image: bytes, tail: bytes) -> None:
    """Writes the image's size, the public fact and the first tail bytes."""
    write_line(
        f"Image {name}: {len(image)} bytes, {len(image) // SECTOR} sectors "
        f"of {SECTOR} bytes"
    )
    write_line(
        "Public fact: a tar archive ends in at least two blocks of 512 zero "
        f"bytes, so the last {ZERO_TAIL_BYTES} bytes of the image, bytes "
        f"{len(image) - ZERO_TAIL_BYTES} to {len(image) - 1}, are c = 0 XOR z: "
        "keystream itself"
    )
    write_line(f"  the first {_TAIL_PREVIEW} of them:")
    hex_lines(tail[:_TAIL_PREVIEW])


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


def _samples(plain: bytes, end: int) -> list[int]:
    """Picks the sectors shown: the first one reached, the last with data, sector 0."""
    reached = end // SECTOR - 1
    # The highest sector in front of the tail that is not all zeros.
    data = next(
        (
            s
            for s in range(reached, -1, -1)
            if any(plain[s * SECTOR : (s + 1) * SECTOR])
        ),
        0,
    )
    return sorted({reached, data, 0}, reverse=True)


def show_backwards(solved: TailSolve, plain: bytes, finding: ImageFinding) -> None:
    """Writes the walk back: the step, three sample sectors, the state reached."""
    end = solved.offset
    write_line(
        f"Running the generator backwards from sector {end // SECTOR - 1} to sector 0"
    )
    labelled("step", _REVERSE[solved.family], width=6)
    for sector in _samples(plain, end):
        text = as_text(plain[sector * SECTOR : (sector + 1) * SECTOR])
        labelled(f"sector {sector}", preview(text), width=11)
    key = finding.key
    if key is None:
        return
    # The state after the last step back is the key's own start.
    if isinstance(key, LcgKey):
        labelled("rho_0", f"{key.start}, {end // 4} steps back from the tail")
    else:
        labelled(
            "state",
            f"0x{key.state:0{(key.length + 3) // 4}x} (sigma_0 .. sigma_"
            f"{{L-1}}), {8 * end} steps back from the tail",
        )


def show_archive(finding: ImageFinding) -> None:
    """Writes the file names, the SHA-256 and the magic of the decrypted archive."""
    if finding.key is None:
        return
    names = ", ".join(finding.files) if finding.files else "none read"
    labelled("files", f"{len(finding.files)}: {names}", width=8)
    labelled("sha256", finding.archive_sha256, width=8)
    write_line(
        "The first header's magic reads ustar: " + ("yes" if finding.magic_ok else "no")
    )
