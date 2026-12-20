"""Checks for the case figures: the finite element answer over the exact one."""

from __future__ import annotations

import pytest

from app.cases import CASE_NAMES, case_named
from app.figures.case_draw import ELEMENTS, draw_case, frames_for, solution_of
from app.figures.conftest import LayoutCheck, line_points
from app.key import exact_n, exact_u
from app.numeric.recover import force_at


@pytest.mark.parametrize("name", CASE_NAMES)
def test_the_force_has_one_step_per_element(name: str) -> None:
    # Property: N_h is drawn as one piece per element, no more, no fewer.
    figure = draw_case(name)
    for e in range(ELEMENTS):
        assert len(line_points(figure, f"step-{e}")) == 2
    with pytest.raises(AssertionError):
        line_points(figure, f"step-{ELEMENTS}")


@pytest.mark.parametrize("name", CASE_NAMES)
def test_the_plotted_displacements_are_the_solutions_in_mm(name: str) -> None:
    # Property: the markers stand at the nodes with u_h of the solve, in mm.
    case = case_named(name)
    solution = solution_of(name)
    u_frame, _ = frames_for(case)
    figure = draw_case(name)
    points = line_points(figure, "fe-u")
    nodes = [float(x) for x in solution.mesh.nodes]
    assert len(points) == len(nodes) == ELEMENTS + 1
    for (px, py), x, d in zip(
        points, nodes, solution.displacements.tolist(), strict=True
    ):
        assert px == pytest.approx(u_frame.px(x), abs=1e-5)
        assert py == pytest.approx(u_frame.py(d * 1e3), abs=1e-5)


@pytest.mark.parametrize("name", CASE_NAMES)
def test_the_exact_curves_are_the_keys_in_mm_and_kn(name: str) -> None:
    # Property: the grey curves are the answer key, u in mm and N in kN.
    case = case_named(name)
    u_frame, n_frame = frames_for(case)
    figure = draw_case(name)
    for gid, frame, key, scale in (
        ("exact-u", u_frame, exact_u(case), 1e3),
        ("exact-n", n_frame, exact_n(case), 1e-3),
    ):
        for px, py in line_points(figure, gid)[::10]:
            x = frame.x_range[0] + (px - frame.left) / frame.width * (
                frame.x_range[1] - frame.x_range[0]
            )
            assert py == pytest.approx(frame.py(key(x) * scale), abs=1e-4)


@pytest.mark.parametrize("name", CASE_NAMES)
def test_each_step_is_the_recovered_force_in_kn(name: str) -> None:
    # Property: a step runs between N_h at the element's two ends, in kN.
    case = case_named(name)
    solution = solution_of(name)
    _, n_frame = frames_for(case)
    figure = draw_case(name)
    for e in range(ELEMENTS):
        ends = line_points(figure, f"step-{e}")
        for (_, py), xi in zip(ends, (-1.0, 1.0), strict=True):
            n_h = force_at(solution.mesh, solution.displacements, e, xi, case.stiffness)
            assert py == pytest.approx(n_frame.py(n_h * 1e-3), abs=1e-5)


@pytest.mark.parametrize("name", CASE_NAMES)
def test_the_figure_keeps_its_margins(name: str, check_layout: LayoutCheck) -> None:
    # Property: the figure fits a column and nothing touches an edge.
    check_layout(draw_case(name))
