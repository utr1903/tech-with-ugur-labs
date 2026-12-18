"""Checks that the cut-out slices show every force in its positive sense."""

from __future__ import annotations

import pytest
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from app.figures.conftest import (
    LayoutCheck,
    Point,
    TextsById,
    arrow_ends,
    text_position,
    turning,
)
from app.figures.slices import draw_bar_slice, draw_beam_slice


def _faces(figure: Figure) -> tuple[Point, Point]:
    """Returns the centres of the slice's left and right faces."""
    (box,) = [p for p in figure.findobj(Rectangle) if p.get_gid() == "slice"]
    y = box.get_y() + box.get_height() / 2
    return (box.get_x(), y), (box.get_x() + box.get_width(), y)


def test_the_bar_slice_labels_use_the_notation(texts_by_id: TextsById) -> None:
    # Property: the forces, the load, the length and the axes carry the
    # README's symbols.
    found = texts_by_id(draw_bar_slice())
    assert found["N-left"] == "$N$"
    assert found["N-right"] == r"$N + \mathrm{d}N$"
    assert found["q"] == r"$q\,\mathrm{d}x$"
    assert found["dx"] == r"$\mathrm{d}x$"
    assert found["axis-x"] == "$x$"
    assert found["axis-u"] == "$u$"
    assert found["caption"] == "positive as drawn"


def test_the_bar_slice_pulls_out_of_both_faces() -> None:
    # Property: N on the left face points -x, N + dN on the right face +x,
    # q dx and u point +x; each arrow starts at or beyond its face.
    figure = draw_bar_slice()
    (left, y), (right, _) = _faces(figure)
    tail, tip = arrow_ends(figure, "arrow-N-left")
    assert tip[0] < tail[0] <= left + 1e-9 and tip[1] == pytest.approx(y)
    tail, tip = arrow_ends(figure, "arrow-N-right")
    assert tip[0] > tail[0] >= right - 1e-9 and tip[1] == pytest.approx(y)
    for gid in ("arrow-q", "arrow-x", "arrow-u"):
        tail, tip = arrow_ends(figure, gid)
        assert tip[0] > tail[0] and tip[1] == pytest.approx(tail[1])


def test_the_bar_slice_labels_sit_by_their_arrows() -> None:
    # Property: N is written left of the slice, N + dN right of it.
    figure = draw_bar_slice()
    (left, _), (right, _) = _faces(figure)
    assert text_position(figure, "N-left")[0] < left
    assert text_position(figure, "N-right")[0] > right


def test_the_bar_slice_fits_the_page(check_layout: LayoutCheck) -> None:
    # Property: width, text size and margins are within the figure rules.
    check_layout(draw_bar_slice())


def test_the_beam_slice_labels_use_the_notation(texts_by_id: TextsById) -> None:
    # Property: the forces, the load, the length and the axes carry the
    # README's symbols.
    found = texts_by_id(draw_beam_slice())
    assert found["V-left"] == "$V$"
    assert found["M-left"] == "$M$"
    assert found["V-right"] == r"$V + \mathrm{d}V$"
    assert found["M-right"] == r"$M + \mathrm{d}M$"
    assert found["q"] == r"$q\,\mathrm{d}x$"
    assert found["dx"] == r"$\mathrm{d}x$"
    assert found["axis-x"] == "$x$"
    assert found["axis-z"] == "$z$"
    assert found["axis-w"] == "$w$"
    assert found["caption"] == "positive as drawn"


def test_z_w_and_q_point_down_the_page() -> None:
    # Property: z, w and every arrow of q dx have their head below their
    # tail, since z points down.
    figure = draw_beam_slice()
    for gid in ("arrow-z", "arrow-w", "load-0", "load-1", "load-2", "load-3"):
        tail, tip = arrow_ends(figure, gid)
        assert tip[1] < tail[1] and tip[0] == pytest.approx(tail[0]), gid
    tail, tip = arrow_ends(figure, "arrow-x")
    assert tip[0] > tail[0]


def test_shear_points_down_on_the_right_face_and_up_on_the_left() -> None:
    # Property: V + dV acts in +z (down) on the face with normal +x; V acts
    # in -z (up) on the face with normal -x.
    figure = draw_beam_slice()
    (left, _), (right, _) = _faces(figure)
    tail, tip = arrow_ends(figure, "arrow-V-right")
    assert tip[1] < tail[1] and tip[0] > right
    tail, tip = arrow_ends(figure, "arrow-V-left")
    assert tip[1] > tail[1] and tip[0] < left


def test_sagging_moment_turns_opposite_ways_on_the_two_faces() -> None:
    # Property: positive M stretches the bottom fibre, so on the right face
    # it pulls the bottom to +x and pushes the top to -x (counter-clockwise
    # on the page); on the left face the sense is reversed (clockwise).
    figure = draw_beam_slice()
    left, right = _faces(figure)
    assert turning(figure, "arrow-M-right", right) > 0
    assert turning(figure, "arrow-M-left", left) < 0
    assert arrow_ends(figure, "arrow-M-right")[1][0] > right[0]
    assert arrow_ends(figure, "arrow-M-left")[1][0] < left[0]


def test_the_beam_slice_fits_the_page(check_layout: LayoutCheck) -> None:
    # Property: width, text size and margins are within the figure rules.
    check_layout(draw_beam_slice())
