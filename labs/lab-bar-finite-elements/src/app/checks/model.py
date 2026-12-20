"""Step 14, what one line of `make check` is, and every limit it uses.

Each check turns a solved study into `CheckResult` records: what was
computed, the value, the limit and whether the value is inside it. The
limits live here, in one place, so a reader finds every tolerance of the
lab on one screen.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.study.converge import Study

# Rounding level: what a correct double-precision run stays below.
ROUNDING = 1e-12
# Solver (check 1): K 1 against max|K|, then d, C and the residual.
NULL_SUM_LIMIT = 1e-12
FACTOR_LIMIT = 1e-12
# d against NumPy and the residual carry the conditioning of K: on 64
# quadratic elements (127 unknowns) they measure 1.5e-12 and 3.6e-12, so
# the limit is 1e-11, three times the largest measured value.
SOLVE_LIMIT = 1e-11
# Answer key (check 2): the largest relative errors on the last mesh.
KEY_U_LIMIT = 1e-3
# N_h of a linear element is a step function, so its limit is looser.
# The measured largest on 64 elements is 2.3e-2 (the ramp); twice that.
KEY_N_LIMIT = {1: 5e-2, 2: 1e-3}
# Rates (check 3): how far a measured slope may sit from the theory.
SLOPE_TOLERANCE = 0.05
# Exact nodes (check 4): exact for constant EA, visibly not for the taper.
NODES_EXACT_LIMIT = 1e-12
NODES_TAPER_FLOOR = 1e-10
# Energy (check 5) and reactions (check 6).
ENERGY_SLACK = 1e-12
REACTION_LIMIT = 1e-12


@dataclass(frozen=True)
class CheckResult:
    """One computed statement, the limit it is held to and whether it holds."""

    # "solver" | "answer key" | "rates" | "exact nodes" | "energy" | "reactions"
    check: str
    case: str
    order: int
    meshes: str  # "1…64" or "4": the element counts the value is taken over
    computed: str  # what was computed, e.g. "largest |K1| / max|K|"
    value: float
    shown: str  # the value as printed
    limit: str  # the limit as printed
    passed: bool


def sci(value: float) -> str:
    """A value to two significant digits in scientific form."""
    return f"{value:.1e}"


def meshes_of(study: Study) -> str:
    """The element counts of a study: `1…64`, or the one count alone."""
    counts = [result.elements for result in study.results]
    if len(counts) == 1:
        return str(counts[0])
    return f"{counts[0]}…{counts[-1]}"


def line_of(result: CheckResult) -> str:
    """The printed line: what was computed, its value and its limit."""
    text = (
        f"{result.check}: {result.case}, p={result.order}, {result.meshes} "
        f"elements: {result.computed} = {result.shown} (limit {result.limit})"
    )
    return text if result.passed else f"{text}  (does not hold)"
