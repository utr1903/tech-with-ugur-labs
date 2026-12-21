"""Checks for the B-matrix figure: node blocks and the pattern of zeros."""

from __future__ import annotations

import numpy as np

from app.figures.bmatrix_draw import BLOCK_FILLS, draw_b_matrix
from app.figures.conftest import LayoutCheck, TextsById, fill_of
from app.numeric.tensors import b_matrix


def test_each_node_block_has_its_own_colour() -> None:
    # Property: the four column pairs are shaded in four different colours.
    figure = draw_b_matrix()
    fills = [fill_of(figure, f"block-{a}") for a in (1, 2, 3, 4)]
    assert fills == [c.lower() for c in BLOCK_FILLS]
    assert len(set(fills)) == 4


def test_the_zero_pattern_is_the_one_of_b(texts_by_id: TextsById) -> None:
    # Property: an entry is written as zero exactly where b_matrix has a
    # zero, for a gradient with no zero in it.
    grads = np.arange(1.0, 9.0).reshape(4, 2)
    b = b_matrix(grads)
    found = texts_by_id(draw_b_matrix())
    for row in range(3):
        for col in range(8):
            assert (found[f"entry-{row + 1}-{col + 1}"] == "$0$") == (
                b[row, col] == 0.0
            )


def test_the_entries_are_the_gradients_in_the_places_of_b(
    texts_by_id: TextsById,
) -> None:
    # Property: entry (row, column) shows psi_{a,i} with the node a of its
    # column pair and i the derivative b_matrix puts there; the shear row
    # holds both derivatives, in the order (psi_{a,2}, psi_{a,1}).
    found = texts_by_id(draw_b_matrix())
    assert found["entry-1-3"] == r"$\psi_{2,1}$"
    assert found["entry-2-4"] == r"$\psi_{2,2}$"
    assert found["entry-3-5"] == r"$\psi_{3,2}$"
    assert found["entry-3-6"] == r"$\psi_{3,1}$"


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_b_matrix())
