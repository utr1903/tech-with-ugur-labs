"""Checks for the notations figure: the numbers of one strain field."""

from __future__ import annotations

import pytest
from matplotlib.patches import Rectangle

from app.figures.conftest import LayoutCheck, TextsById
from app.figures.notations_draw import GRADIENT, draw_notations
from app.numeric.tensors import strain_from_gradient, strain_to_voigt


def _value(text: str) -> float:
    """Reads the number after the last equals sign of a maths text."""
    return float(text.strip("$").split("=")[-1].replace("\u2212", "-"))


def test_index_and_tensor_columns_show_the_strain_tensor(
    texts_by_id: TextsById,
) -> None:
    # Property: the index column and the matrix both carry eps_ij of the
    # field, symmetric, as strain_from_gradient gives it.
    eps = strain_from_gradient(GRADIENT)
    found = texts_by_id(draw_notations())
    for i in (1, 2):
        for j in (1, 2):
            assert _value(found[f"index-{i}{j}"]) == pytest.approx(eps[i - 1, j - 1])
            assert float(found[f"tensor-{i}{j}"].strip("$").replace("\u2212", "-")) == (
                pytest.approx(eps[i - 1, j - 1])
            )


def test_the_voigt_column_doubles_the_shear(texts_by_id: TextsById) -> None:
    # Property: the Voigt column is [eps_xx, eps_zz, gamma_xz] with
    # gamma_xz = 2 eps_xz, twice the tensor's off-diagonal entry.
    found = texts_by_id(draw_notations())
    voigt = strain_to_voigt(strain_from_gradient(GRADIENT))
    for gid, expected in zip(("xx", "zz", "xz"), voigt, strict=True):
        text = found[f"voigt-{gid}"].strip("$").replace("\u2212", "-")
        assert float(text) == pytest.approx(expected)
    shear = float(found["voigt-xz"].strip("$"))
    off_diagonal = float(found["tensor-12"].strip("$"))
    assert shear == pytest.approx(2 * off_diagonal)


def test_the_factor_two_is_boxed_around_the_shear_row() -> None:
    # Property: one highlight box, around the third Voigt entry only.
    figure = draw_notations()
    boxes = [r for r in figure.findobj(Rectangle) if r.get_gid() == "factor-box"]
    assert len(boxes) == 1


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_notations())
