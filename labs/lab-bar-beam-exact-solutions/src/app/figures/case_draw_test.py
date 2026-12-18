"""Checks that each load case is drawn with the lecture's sign conventions."""

from __future__ import annotations

import pytest
from matplotlib.figure import Figure
from matplotlib.patches import Polygon

from app.cases.catalogue import CASES, case_named
from app.cases.model import Case
from app.figures.case_draw import POINTS, draw_case
from app.figures.conftest import LayoutCheck, TextsById, arrow_ends, line_points
from app.figures.curves import magnification, sample
from app.figures.layout import LEFT, RIGHT, SPAN
from app.reference.section import REFERENCE, TAPER

BEAMS = [case for case in CASES if case.structure == "beam"]
BARS = [case for case in CASES if case.structure == "bar"]


def _zero(figure: Figure, gid: str) -> float:
    """The page y of the zero line of the diagram `gid`."""
    return line_points(figure, f"{gid}-zero")[0][1]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.name)
def test_every_case_has_three_panels_under_its_title(
    case: Case, texts_by_id: TextsById, check_layout: LayoutCheck
) -> None:
    # Property: structure, forces and deformed shape; the title is the
    # case's; every shape keeps its margins and every text is legible.
    figure = draw_case(case)
    assert len(figure.axes) == 3
    assert texts_by_id(figure)["title"] == case.title
    check_layout(figure)


@pytest.mark.parametrize("case", BEAMS, ids=lambda c: c.name)
def test_a_beam_deflects_downward_magnified_as_its_heading_says(
    case: Case, texts_by_id: TextsById
) -> None:
    # Property: the heading names magnification(...) of both theories, and
    # w is drawn below the undeformed axis by exactly N times its value on
    # the page's x scale.
    figure = draw_case(case)
    curves = [
        sample(case.name, t, "w", points=POINTS)
        for t in ("euler-bernoulli", "timoshenko")
    ]
    factor = magnification(curves, REFERENCE.length)
    heading = texts_by_id(figure)["deformed-heading"]
    assert heading.endswith(f"magnified ×{factor:g}")
    zero = _zero(figure, "w")
    for tag, curve in zip(("EB", "T"), curves, strict=True):
        drawn = line_points(figure, f"w-curve-{tag}")
        assert all(y <= zero + 1e-12 for _, y in drawn)
        deepest = min(y for _, y in drawn)
        expected = zero - factor * SPAN / REFERENCE.length * max(curve.ys)
        assert deepest == pytest.approx(expected, rel=1e-9)


@pytest.mark.parametrize("case", BARS, ids=lambda c: c.name)
def test_a_bar_shows_n_and_u_drawn_up(case: Case, texts_by_id: TextsById) -> None:
    # Property: one N diagram in kN and one u diagram in mm, positive up.
    figure = draw_case(case)
    found = texts_by_id(figure)
    assert "$N$ in kN" in found["N-heading"]
    assert "$u$ in mm" in found["u-heading"]
    u = sample(case.name, "bar", "u", points=POINTS)
    tip = line_points(figure, "u-curve")[-1][1]
    assert (tip > _zero(figure, "u")) == (u.ys[-1] > 0)


def test_the_simple_beam_labels_its_shear_and_moment(texts_by_id: TextsById) -> None:
    # Property: V = +5 kN at x = 0 and -5 kN at x = L, drawn up then down;
    # M peaks at 1.25 kNm, drawn below its zero line; same in both theories.
    figure = draw_case(case_named("beam-simple-uniform"))
    found = texts_by_id(figure)
    assert found["V-start"] == "5 kN"
    assert found["V-end"] == "−5 kN"
    assert found["M-peak-100"] == "1.25 kNm"
    assert found["w-peak-100-EB"] == "EB 0.149 mm"
    assert "same in both theories" in found["forces-heading"]
    v = line_points(figure, "V-curve")
    assert v[0][1] > _zero(figure, "V") > v[-1][1]
    assert all(
        y <= _zero(figure, "M") + 1e-12 for _, y in line_points(figure, "M-curve")
    )


def test_the_cantilever_hogs_with_its_largest_moment_at_the_wall(
    texts_by_id: TextsById,
) -> None:
    # Property: V = +P constant, M = -P (L - x), w(L) = P L^3 / 3EI.
    found = texts_by_id(draw_case(case_named("beam-cantilever-tip-force")))
    assert found["V-start"] == found["V-end"] == "10 kN"
    assert found["M-start"] == "−10 kNm"
    assert "M-end" not in found
    assert found["w-end-EB"] == "EB 3.81 mm"


def test_the_propped_beam_shows_both_theories_where_they_differ(
    texts_by_id: TextsById,
) -> None:
    # Property: the indeterminate propped beam's V and M differ, so both
    # are drawn and labelled: M(0) = -qL^2/8 in EB, slightly less in T.
    found = texts_by_id(draw_case(case_named("beam-propped-uniform")))
    assert "differ" in found["forces-heading"]
    assert found["M-start-EB"] == "EB −1.25 kNm"
    assert found["M-start-T"] == "T −1.24 kNm"
    assert found["V-end-EB"] == "EB −3.75 kN"
    assert found["V-end-T"] == "T −3.76 kN"
    # The sagging peak near x = 5L/8 is labelled in both theories.
    peaks = {g: t for g, t in found.items() if g.startswith("M-peak-")}
    assert sorted(t.split()[0] for t in peaks.values()) == ["EB", "T"]
    assert "EB 0.703 kNm" in peaks.values()


@pytest.mark.parametrize(
    ("name", "kinds"),
    [
        ("bar-fixed-fixed-ramp", {"start-wall", "end-wall"}),
        ("beam-simple-uniform", {"start-support", "end-support", "end-roller-line"}),
        ("beam-propped-uniform", {"start-wall", "end-support", "end-roller-line"}),
        ("beam-cantilever-uniform", {"start-wall"}),
    ],
)
def test_the_supports_are_the_cases(name: str, kinds: set[str]) -> None:
    # Property: each end carries the support the case names, nothing else.
    axis = draw_case(case_named(name)).axes[0]
    drawn = {p.get_gid() for p in axis.patches} | {ln.get_gid() for ln in axis.lines}
    supports = {g for g in drawn if g and g.startswith(("start-", "end-"))}
    assert supports == kinds


def test_beam_loads_point_down_and_bar_loads_along_x() -> None:
    # Property: q on a beam acts along z (down the page); the ramp on a bar
    # acts along +x and grows to the right; P on a cantilever is at x = L.
    beam = draw_case(case_named("beam-simple-uniform"))
    (tx, ty), (hx, hy) = arrow_ends(beam, "load-0")
    assert hy < ty and hx == pytest.approx(tx)
    ramp = draw_case(case_named("bar-fixed-fixed-ramp"))
    lengths = []
    for i in range(5):
        (tx, _), (hx, _) = arrow_ends(ramp, f"load-{i}")
        assert hx > tx
        lengths.append(hx - tx)
    assert lengths == sorted(lengths) and lengths[0] < lengths[-1]
    tip = draw_case(case_named("beam-cantilever-tip-force"))
    (tx, ty), (hx, hy) = arrow_ends(tip, "point-load")
    assert hx == pytest.approx(RIGHT) and hy < ty
    pull = draw_case(case_named("bar-tip-force"))
    (tx, _), (hx, _) = arrow_ends(pull, "point-load")
    assert tx == pytest.approx(RIGHT) and hx > tx


def test_the_tapered_bar_narrows_to_one_minus_alpha() -> None:
    # Property: the member's depth at x = L is (1 - alpha) of that at 0.
    axis = draw_case(case_named("bar-taper-tip-force")).axes[0]
    (shape,) = [p for p in axis.patches if p.get_gid() == "member"]
    assert isinstance(shape, Polygon)
    corners = [(float(x), float(y)) for x, y in shape.get_xy()]
    near = [y for x, y in corners if x == pytest.approx(LEFT)]
    far = [y for x, y in corners if x == pytest.approx(RIGHT)]
    assert max(far) - min(far) == pytest.approx((1 - TAPER) * (max(near) - min(near)))


def test_the_ramp_bar_is_in_tension_at_0_and_compression_at_l(
    texts_by_id: TextsById,
) -> None:
    # Property: N(0) = q_0 L/6 = 1.67 kN drawn above the zero line and
    # N(L) = -q_0 L/3 = -3.33 kN drawn below it.
    figure = draw_case(case_named("bar-fixed-fixed-ramp"))
    found = texts_by_id(figure)
    assert found["N-start"] == "1.67 kN"
    assert found["N-end"] == "−3.33 kN"
    n = line_points(figure, "N-curve")
    assert n[0][1] > _zero(figure, "N") > n[-1][1]


def test_the_clamped_beam_hogs_at_both_walls(texts_by_id: TextsById) -> None:
    # Property: M(0) = M(L) = -qL^2/12 = -0.833 kNm, drawn above the line
    # (tension at the top), and +qL^2/24 at midspan drawn below it.
    figure = draw_case(case_named("beam-fixed-fixed-uniform"))
    found = texts_by_id(figure)
    assert found["M-start"] == found["M-end"] == "−0.833 kNm"
    m, zero = line_points(figure, "M-curve"), _zero(figure, "M")
    assert m[0][1] > zero and m[-1][1] > zero and m[len(m) // 2][1] < zero


def test_the_cantilever_diagrams_lie_on_the_right_sides() -> None:
    # Property: V = +P lies above its zero line everywhere; M = -P (L - x)
    # starts above its zero line (hogging, drawn up) and ends on it.
    figure = draw_case(case_named("beam-cantilever-tip-force"))
    v_zero, m_zero = _zero(figure, "V"), _zero(figure, "M")
    assert all(y > v_zero for _, y in line_points(figure, "V-curve"))
    m = line_points(figure, "M-curve")
    assert m[0][1] > m_zero and m[-1][1] == pytest.approx(m_zero)
    assert all(y >= m_zero - 1e-12 for _, y in m)


def test_the_midspan_jump_in_v_is_vertical_at_the_load() -> None:
    # Property: V is drawn through two points at x = L/2, +P/2 then -P/2,
    # so the jump stands vertical under the force.
    figure = draw_case(case_named("beam-simple-midspan-force"))
    v, zero = line_points(figure, "V-curve"), _zero(figure, "V")
    middle = (LEFT + RIGHT) / 2
    at_load = [y for x, y in v if x == pytest.approx(middle)]
    assert len(at_load) == 2
    assert at_load[0] > zero > at_load[1]
    assert at_load[0] - zero == pytest.approx(zero - at_load[1])
