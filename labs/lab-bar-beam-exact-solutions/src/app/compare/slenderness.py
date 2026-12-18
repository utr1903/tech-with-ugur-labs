"""Lecture steps 4 and 5: the two beam theories over the slenderness L/h.

The same cantilever and propped beam are evaluated at lengths L = s h,
with the height h fixed, for s from 1 (a block) to 100 (a slender rod).
The Timoshenko result is divided by the Euler-Bernoulli one; the shear
flexibility Omega = EI / (kappa G A L^2) is what separates them.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import sympy as sp

from app.cases.catalogue import case_named, solve_case
from app.errors import CheckError, LabError
from app.logging_setup import Logger
from app.reference.section import REFERENCE, Section, numbers
from app.symbols import L, Q, X

# Slenderness L/h of the sweep, from stocky to slender.
SWEEP: tuple[float, ...] = (1, 2, 3, 5, 10, 20, 50, 100)

_TIP_FORCE = "beam-cantilever-tip-force"
_PROPPED = "beam-propped-uniform"


@dataclass(frozen=True)
class RatioRow:
    """The tip deflection ratio at one slenderness."""

    slenderness: float  # L / h
    solved: float  # w_T(L) / w_EB(L) from the two solutions
    closed_form: float  # 1 + (1 + nu) / (2 kappa) (h / L)^2


@dataclass(frozen=True)
class ReactionRow:
    """The propped beam's reaction at the roller at one slenderness."""

    slenderness: float  # L / h
    solved: float  # R_L / (q L) from the Timoshenko solution
    by_formula: float  # 3/8 (1 + 4 Omega) / (1 + 3 Omega)


def section_at(slenderness: float) -> Section:
    """The reference section with length L = s h."""
    return replace(REFERENCE, length=slenderness * REFERENCE.height)


def closed_form_ratio(
    slenderness: float, *, poisson: float, shear_factor: float
) -> float:
    """w_T(L) / w_EB(L) = 1 + (1 + nu) / (2 kappa) (h / L)^2."""
    return 1 + (1 + poisson) / (2 * shear_factor) / slenderness**2


def omega(section: Section) -> float:
    """Omega = EI / (kappa G A L^2)."""
    return section.bending_stiffness / (section.shear_stiffness * section.length**2)


def _ratio_rows(log: Logger) -> tuple[RatioRow, ...]:
    """Solves the tip-force cantilever in both theories and divides w(L)."""
    case = case_named(_TIP_FORCE)
    euler = solve_case(case, "euler-bernoulli", log=log).fields["w"].subs(X, L)
    timoshenko = solve_case(case, "timoshenko", log=log).fields["w"].subs(X, L)
    rows = []
    for s in SWEEP:
        section = section_at(s)
        values = numbers(case, section)
        rows.append(
            RatioRow(
                slenderness=s,
                solved=float(timoshenko.subs(values) / euler.subs(values)),
                closed_form=closed_form_ratio(
                    s, poisson=section.poisson, shear_factor=section.shear_factor
                ),
            )
        )
    return tuple(rows)


def _reaction_rows(log: Logger) -> tuple[ReactionRow, ...]:
    """R_L / (q L) of the propped beam, from V(L) and from the formula."""
    case = case_named(_PROPPED)
    shear: sp.Expr = solve_case(case, "timoshenko", log=log).fields["V"]
    rows = []
    for s in SWEEP:
        section = section_at(s)
        values = numbers(case, section)
        load = values[Q] * section.length
        w = omega(section)
        rows.append(
            ReactionRow(
                slenderness=s,
                # R_L = -V(L)
                solved=float(-shear.subs(X, L).subs(values)) / load,
                # R_L / (q L) = 3/8 (1 + 4 Omega) / (1 + 3 Omega)
                by_formula=0.375 * (1 + 4 * w) / (1 + 3 * w),
            )
        )
    return tuple(rows)


def ratio_rows(*, log: Logger) -> tuple[RatioRow, ...]:
    """w_T(L) / w_EB(L) of the tip-force cantilever over the sweep."""
    try:
        log.info("Comparing the tip deflections...", sweep=len(SWEEP))
        rows = _ratio_rows(log)
    except LabError:
        log.exception("Comparing the tip deflections failed.", sweep=len(SWEEP))
        raise
    except Exception as err:
        log.exception("Comparing the tip deflections failed.", sweep=len(SWEEP))
        raise CheckError(f"cannot compare the tip deflections: {err}") from err
    else:
        log.info("Comparing the tip deflections succeeded.", rows=len(rows))
        return rows


def propped_reaction_rows(*, log: Logger) -> tuple[ReactionRow, ...]:
    """R_L / (q L) of the propped beam over the sweep."""
    try:
        log.info("Comparing the propped reactions...", sweep=len(SWEEP))
        rows = _reaction_rows(log)
    except LabError:
        log.exception("Comparing the propped reactions failed.", sweep=len(SWEEP))
        raise
    except Exception as err:
        log.exception("Comparing the propped reactions failed.", sweep=len(SWEEP))
        raise CheckError(f"cannot compare the propped reactions: {err}") from err
    else:
        log.info("Comparing the propped reactions succeeded.", rows=len(rows))
        return rows
