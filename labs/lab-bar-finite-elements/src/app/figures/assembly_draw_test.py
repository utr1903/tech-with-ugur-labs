"""Checks for the assembly figure: two element blocks in a 3 x 3 matrix."""

from __future__ import annotations

from app.figures.assembly_draw import (
    BOTH,
    ELEMENT_1,
    ELEMENT_2,
    draw_assembly,
    stiffness,
)
from app.figures.conftest import LayoutCheck, TextsById, fill_of


def test_the_cells_are_shaded_by_the_elements_that_reach_them() -> None:
    # Property: element 1 reaches rows/columns 1-2, element 2 rows/columns
    # 2-3; only the shared centre cell has the colour of both, the corners
    # outside both blocks stay white.
    figure = draw_assembly()
    expected = {
        (1, 1): ELEMENT_1,
        (1, 2): ELEMENT_1,
        (2, 1): ELEMENT_1,
        (2, 2): BOTH,
        (2, 3): ELEMENT_2,
        (3, 2): ELEMENT_2,
        (3, 3): ELEMENT_2,
        (1, 3): "#ffffff",
        (3, 1): "#ffffff",
    }
    for (row, column), colour in expected.items():
        assert fill_of(figure, f"cell-{row}-{column}") == colour


def test_the_three_colours_differ() -> None:
    # Property: the shared colour is a third colour, told apart from both.
    assert len({ELEMENT_1, ELEMENT_2, BOTH}) == 3


def test_the_cells_show_the_assembled_matrix(texts_by_id: TextsById) -> None:
    # Property: the numbers in the 3 x 3 are the entries of K from the
    # assembly of two linear elements, the centre one as a sum.
    k = stiffness()
    assert k.tolist() == [[1.0, -1.0, 0.0], [-1.0, 2.0, -1.0], [0.0, -1.0, 1.0]]
    texts = texts_by_id(draw_assembly())
    assert texts["value-1-1"] == "$1$"
    assert texts["value-1-2"] == "$-1$"
    assert texts["value-2-2"] == "$1 + 1 = 2$"
    assert texts["value-1-3"] == "$0$"


def test_the_legend_states_the_shared_colour(texts_by_id: TextsById) -> None:
    # Property: the legend says what the third colour means.
    assert "add" in texts_by_id(draw_assembly())["legend-both"]


def test_the_figure_keeps_its_margins(check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_assembly())
