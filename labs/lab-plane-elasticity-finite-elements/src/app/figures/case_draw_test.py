"""Checks for the case figures: what is plotted is what the solve produced."""

from __future__ import annotations

import math

import pytest
from matplotlib.figure import Figure
from matplotlib.patches import Polygon

from app.figures.case_draw import draw_case
from app.figures.case_layout import layout_of, magnification, solution_of
from app.figures.case_stress import (
    CASE_COMPONENT,
    stress_colour,
    stress_limit,
    stresses,
)
from app.figures.conftest import LayoutCheck, TextsById, fill_of
from app.numeric.recover import centroid, point_at, stress_at

CASES = tuple(CASE_COMPONENT)


def _vertices(figure: Figure, gid: str) -> list[tuple[float, float]]:
    """Returns the vertices of the polygon `gid`, closing vertex dropped."""
    for patch in figure.findobj(Polygon):
        if patch.get_gid() == gid:
            return [(float(x), float(z)) for x, z in patch.get_xy()][:-1]
    raise AssertionError(gid)


@pytest.mark.parametrize("case", CASES)
def test_the_magnification_is_a_round_number_near_a_tenth_of_the_length(
    case: str,
) -> None:
    # Property: the factor is 1, 2 or 5 times a power of ten, and the
    # largest displacement, magnified, is between 5 and 20 percent of the length.
    solution = solution_of(case)
    factor = magnification(case)
    mantissa = factor / 10 ** math.floor(math.log10(factor))
    assert mantissa in (1, 2, 5)
    length = float(solution.problem.mesh.nodes[:, 0].max())
    largest = float(abs(solution.displacements).max())
    assert 0.05 <= factor * largest / length <= 0.2


@pytest.mark.parametrize("case", CASES)
def test_the_deformed_mesh_is_the_nodes_moved_by_factor_times_d(case: str) -> None:
    # Property: every deformed vertex minus its undeformed vertex, in
    # page units over the page scale, is the factor times the solve's
    # nodal displacement.
    solution = solution_of(case)
    layout = layout_of(case)
    figure = draw_case(case)
    factor = magnification(case)
    for k, nodes in enumerate(solution.problem.mesh.elements, start=1):
        before = _vertices(figure, f"undeformed-{k}")
        after = _vertices(figure, f"deformed-{k}")
        for a, (x0, z0), (x1, z1) in zip(nodes, before, after, strict=True):
            assert (x1 - x0) / layout.scale == pytest.approx(
                factor * solution.displacements[2 * a], abs=1e-5
            )
            assert (z1 - z0) / layout.scale == pytest.approx(
                factor * solution.displacements[2 * a + 1], abs=1e-5
            )


@pytest.mark.parametrize("case", CASES)
def test_every_element_is_filled_with_its_centroid_stress(case: str) -> None:
    # Property: element k is coloured by sigma at its centroid, the
    # finite element value in one panel and the exact value at the same
    # point in the other, on one scale for both.
    solution = solution_of(case)
    figure = draw_case(case)
    component = CASE_COMPONENT[case].index
    fe, exact = stresses(case)
    limit = stress_limit(case)
    assert limit >= max(abs(v) for v in (*fe, *exact))
    for k in range(len(solution.problem.mesh.elements)):
        value = stress_at(solution, k, centroid(solution.problem.mesh.element))[
            component
        ]
        assert fe[k] == pytest.approx(value / 1e6, abs=1e-4)
        assert fill_of(figure, f"fe-{k + 1}") == stress_colour(fe[k], limit)
        assert fill_of(figure, f"exact-{k + 1}") == stress_colour(exact[k], limit)


def test_the_exact_value_is_taken_at_the_centroid_in_the_body() -> None:
    # Property: the shear case's exact sigma_xz is the parabola of the
    # closed form evaluated where the centroid sits, not at a node.
    solution = solution_of("cantilever-end-shear")
    _, exact = stresses("cantilever-end-shear")
    x, z = point_at(solution, 0, (0.0, 0.0))
    h = 0.1
    # Timoshenko-Goodier with c = 0: sigma_xz = 3P/(2bh) (1 - (2z/h)^2).
    expected = 3 * 10e3 / (2 * 0.05 * h) * (1 - (2 * z / h) ** 2) / 1e6
    assert x > 0
    assert exact[0] == pytest.approx(expected, rel=1e-3)


def test_the_components_follow_the_case() -> None:
    # Property: sigma_xx for the moment and the patch, sigma_xz for the shear.
    assert CASE_COMPONENT["patch"].name == "xx"
    assert CASE_COMPONENT["cantilever-end-moment"].name == "xx"
    assert CASE_COMPONENT["cantilever-end-shear"].name == "xz"


@pytest.mark.parametrize("case", CASES)
def test_the_caption_states_the_factor_and_z_points_down(
    case: str, texts_by_id: TextsById, check_layout: LayoutCheck
) -> None:
    # Property: the caption names the magnification, the axes carry the
    # z label, the page's z axis is inverted and the layout is clean.
    figure = draw_case(case)
    texts = texts_by_id(figure)
    assert f"{magnification(case)} times" in texts["caption"]
    assert "(down)" in texts["axis-z-name"]
    assert figure.axes[0].get_ylim()[0] > figure.axes[0].get_ylim()[1]
    check_layout(figure)
