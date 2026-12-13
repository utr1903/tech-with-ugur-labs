"""`make verify`: a rebuilt generator next to the true key, one row per number.

Used for every break that rebuilds a generator: the three on the wire
and both disk images. The keystream itself is always compared; the key's
numbers are compared as the lecture says they can be recovered. For a
secret modulus with g = gcd(Delta_0, mu) > 1, g multipliers give the
same keystream, so alpha is only asked for modulo mu / g.

The verifier holds the truth, so the rows it prints may show the true
multiplier, start state or taps beside Eve's: nothing here is secret
from the reader any more. The log stays free of them.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from math import gcd

from app.generators.lcg import LcgKey, lcg_next
from app.generators.lfsr import LfsrKey
from app.keystream.generator import GeneratorKey, keystream
from app.verify.report import Check

# What a row shows when the finding holds no generator at all.
NO_GENERATOR = "no generator in the finding"

# Hex digits of a SHA-256 shown in a row: enough to tell two apart.
_HASH_DIGITS = 16

# What a finding's key may be: a generator of either family, or nothing.
type Recovered = LcgKey | LfsrKey | None

# The rows of one key: the checks and the sentences printed under them.
type Rows = tuple[tuple[Check, ...], tuple[str, ...]]


def short_hash(data: bytes) -> str:
    """Names `data` by the first hex digits of its SHA-256."""
    return "sha256 " + hashlib.sha256(data).hexdigest()[:_HASH_DIGITS]


def shared_factor(key: LcgKey) -> int:
    """Returns g = gcd(Delta_0, mu) of a key, with Delta_0 = rho_1 - rho_0."""
    # Delta_i = alpha^i * Delta_0 and alpha is coprime to mu, so every
    # difference shares exactly this factor with mu.
    delta = (lcg_next(key, key.start) - key.start) % key.modulus
    return gcd(delta, key.modulus)


def equivalent_lcg(key: LcgKey, multiplier: int) -> LcgKey:
    """The key with `multiplier` whose first state after rho_0 is the same."""
    # beta' = rho_1 - alpha' * rho_0 mod mu keeps rho_1, and with it every
    # later state when alpha' = alpha mod mu/g.
    rho_1 = lcg_next(key, key.start)
    increment = (rho_1 - multiplier * key.start) % key.modulus
    return LcgKey(multiplier % key.modulus, increment, key.modulus, key.start)


def row(target: str, name: str, expected: str, found: str | None) -> Check:
    """A row that matches when `found` is given and equals `expected`."""
    # None: there was no value to compare, so the row cannot match.
    shown = NO_GENERATOR if found is None else found
    return Check(target, name, expected, shown, found == expected)


def keystream_row(
    target: str, label: str, truth: GeneratorKey, found: Recovered, span: int
) -> Check:
    """Compares bytes 0 .. span-1 of both keystreams by their SHA-256."""
    name = f"{label}keystream bytes 0..{span - 1}"
    expected = short_hash(keystream(truth, 0, span))
    seen = None if found is None else short_hash(keystream(found, 0, span))
    return row(target, name, expected, seen)


def _lcg_field(found: Recovered, field: Callable[[LcgKey], int]) -> str | None:
    """One number of Eve's LCG as text, or what she holds instead."""
    if found is None:
        return None
    # A register where an LCG belongs matches none of the LCG's rows.
    return str(field(found)) if isinstance(found, LcgKey) else "an LFSR key"


def _lfsr_field(found: Recovered, field: Callable[[LfsrKey], str]) -> str | None:
    """One value of Eve's LFSR as text, or what she holds instead."""
    if found is None:
        return None
    return field(found) if isinstance(found, LfsrKey) else "an LCG key"


def _multiplier_rows(
    target: str, label: str, truth: LcgKey, found: Recovered, multipliers: int
) -> Rows:
    """The count of multipliers, then alpha exact (g = 1) or modulo mu / g."""
    g = shared_factor(truth)
    # Without a generator Eve's count (0) is not a count of anything.
    counted = None if found is None else str(multipliers)
    count = row(target, f"{label}multipliers = gcd(Delta_0, mu)", str(g), counted)
    if g == 1:
        alpha = _lcg_field(found, lambda k: k.multiplier)
        return (
            count,
            row(target, f"{label}multiplier alpha", str(truth.multiplier), alpha),
        ), ()
    # alpha' = alpha mod mu/g: every such multiplier gives the same keystream.
    step = truth.modulus // g
    residue = _lcg_field(found, lambda k: k.multiplier % step)
    seen = None if residue is None else f"{residue} mod {step}"
    alpha_row = row(
        target,
        f"{label}multiplier alpha mod mu/g",
        f"{truth.multiplier % step} mod {step}",
        seen,
    )
    note = (
        f"{label}{g} multipliers give this same keystream; eve's is one of them: "
        + ("yes" if alpha_row.passed else "no")
    )
    return (count, alpha_row), (note,)


def lcg_checks(
    target: str,
    label: str,
    truth: LcgKey,
    found: Recovered,
    *,
    multipliers: int | None,
    span: int,
) -> Rows:
    """Rows for an LCG; `multipliers` None means the public modulus 2^32."""
    stream = keystream_row(target, label, truth, found, span)
    start = row(
        target,
        f"{label}start rho_0",
        str(truth.start),
        _lcg_field(found, lambda k: k.start),
    )
    beta = _lcg_field(found, lambda k: k.increment)
    increment = row(target, f"{label}increment beta", str(truth.increment), beta)
    # The public modulus: Delta_0 is odd, so alpha and beta are unique.
    if multipliers is None:
        alpha = _lcg_field(found, lambda k: k.multiplier)
        alpha_row = row(
            target, f"{label}multiplier alpha", str(truth.multiplier), alpha
        )
        return (stream, alpha_row, increment, start), ()
    mu = _lcg_field(found, lambda k: k.modulus)
    modulus = row(target, f"{label}modulus mu", str(truth.modulus), mu)
    rows, notes = _multiplier_rows(target, label, truth, found, multipliers)
    # beta = rho_1 - alpha * rho_0, so it is unique exactly when alpha is.
    exact = (increment,) if shared_factor(truth) == 1 else ()
    return (modulus, stream, *rows, *exact, start), notes


def lfsr_checks(
    target: str, label: str, truth: LfsrKey, found: Recovered, *, span: int
) -> tuple[Check, ...]:
    """Rows for an LFSR: L, T(X), sigma_0..sigma_{L-1} exact, then the keystream."""
    length = _lfsr_field(found, lambda k: str(k.length))
    taps = _lfsr_field(found, lambda k: f"0x{k.polynomial:x}")
    state = _lfsr_field(found, lambda k: f"0x{k.state:x}")
    return (
        row(target, f"{label}length L", str(truth.length), length),
        # T(X) as an integer: bit j is tau_j, written in hex.
        row(target, f"{label}taps T(X)", f"0x{truth.polynomial:x}", taps),
        row(
            target, f"{label}state sigma_0..sigma_{{L-1}}", f"0x{truth.state:x}", state
        ),
        keystream_row(target, label, truth, found, span),
    )
