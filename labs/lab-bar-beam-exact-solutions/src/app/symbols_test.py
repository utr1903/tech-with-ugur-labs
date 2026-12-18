"""Checks for the shared symbols and their assumptions."""

from __future__ import annotations

import pytest
import sympy as sp
from sympy import Symbol

from app.symbols import (
    ALPHA,
    CONSTANTS,
    EA,
    EA0,
    EI,
    EPS,
    KEY_NAMES,
    KGA,
    LATEX_NAMES,
    MF,
    NF,
    OMEGA,
    PHI,
    Q0,
    SIG,
    VF,
    E,
    L,
    P,
    Q,
    U,
    W,
    X,
    Z,
)

_POSITIVE = (L, P, Q, Q0, ALPHA, EA, EA0, EI, KGA)


@pytest.mark.parametrize("symbol", _POSITIVE, ids=str)
def test_stiffness_and_load_symbols_are_positive(symbol: Symbol) -> None:
    # Property: positivity lets SymPy simplify without case splits.
    assert symbol.is_positive is True


def test_position_is_nonnegative() -> None:
    # Property: x is non-negative so singularity functions stay simple.
    assert X.is_nonnegative is True


def test_shear_stiffness_prints_as_kappa_g_a() -> None:
    # Property: the shear stiffness reads kappa G A in LaTeX.
    assert LATEX_NAMES[KGA] == r"\kappa GA"
    assert LATEX_NAMES[EA0] == "EA_0"


def test_four_integration_constants() -> None:
    # Property: direct integration of a fourth-order equation needs C_1..C_4.
    assert [str(c) for c in CONSTANTS] == ["C_1", "C_2", "C_3", "C_4"]


def test_unknown_functions_depend_on_position() -> None:
    # Property: u, w and phi are functions of x alone.
    for function in (U, W, PHI):
        assert function.args == (X,)


def test_key_names_match_the_answer_key_parameters() -> None:
    # Property: the answer key spells parameters without Greek letters.
    assert KEY_NAMES[KGA] == "kGA"
    assert KEY_NAMES[Q0] == "q0"
    assert KEY_NAMES[EA0] == "EA0"
    assert KEY_NAMES[ALPHA] == "alpha"
    assert KEY_NAMES[EI] == "EI"


def test_field_functions_depend_on_position() -> None:
    # Property: N, V, M, epsilon and sigma are functions of x alone.
    for function in (NF, VF, MF, EPS, SIG):
        assert function.args == (X,)


def test_modulus_is_positive_and_depth_is_free_of_assumptions() -> None:
    # Property: E is positive; z may take either sign across the section.
    assert E.is_positive is True
    assert Z.is_positive is None
    assert Z.is_negative is None


def test_gamma_is_the_shear_strain_symbol() -> None:
    # Property: gamma is a plain symbol named gamma, distinct from alpha.
    from app.symbols import ALPHA, GAMMA

    assert GAMMA.name == "gamma"
    assert GAMMA != ALPHA


def test_omega_is_positive_and_prints_as_the_greek_letter() -> None:
    # Property: Omega is a positive symbol that pretty-prints as Ω.
    assert OMEGA.is_positive is True
    assert sp.pretty(OMEGA, use_unicode=True) == "Ω"
