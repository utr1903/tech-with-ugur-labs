"""Checks the pad-reuse and crib-drag figures draw the lab's own bytes."""

from __future__ import annotations

from app.figures.conftest import LayoutCheck, TextsById, text_position
from app.figures.examples import (
    CRIB,
    REUSE_M1,
    REUSE_M2,
    REUSE_PAD,
    ReuseRows,
    crib_rows,
    reuse_rows,
)
from app.figures.reuse_draw import draw_crib_drag, draw_pad_reuse


def _rows() -> ReuseRows:
    return reuse_rows(REUSE_M1, REUSE_M2, REUSE_PAD)


def test_every_reuse_cell_is_its_rows_byte(texts_by_id: TextsById) -> None:
    # Property: pad, messages, ciphertexts and both XORs, byte for byte.
    r = _rows()
    found = texts_by_id(draw_pad_reuse(r))
    named = {
        "pad": r.pad,
        "m1": r.m1,
        "m2": r.m2,
        "c1": r.c1,
        "c2": r.c2,
        "cx": r.c_xor,
        "mx": r.m_xor,
    }
    for name, data in named.items():
        assert [found[f"{name}-{i}"] for i in range(5)] == [f"{x:02x}" for x in data]


def test_the_zero_column_is_the_one_labelled(texts_by_id: TextsById) -> None:
    # Property: the label sits over the column where c_1 XOR c_2 is 00.
    r = _rows()
    figure = draw_pad_reuse(r)
    zero = r.c_xor.index(0)
    x = text_position(figure, "same")[0]
    assert text_position(figure, f"cx-{zero}")[0] == x
    assert "same byte" in texts_by_id(figure)["same"]


def test_the_crib_slides_one_column_per_row(texts_by_id: TextsById) -> None:
    # Property: row i holds the crib under columns i .. i+l-1 and what it reveals.
    r = _rows()
    rows = crib_rows(r.c_xor, CRIB, REUSE_M2)
    figure = draw_crib_drag(r.c_xor, CRIB, rows)
    found = texts_by_id(figure)
    for row in rows:
        assert found[f"rev-{row.offset}"] == row.revealed.decode("ascii")
        for j, byte in enumerate(CRIB):
            assert found[f"crib-{row.offset}-{j}"] == chr(byte)
            column = text_position(figure, f"x-{row.offset + j}")[0]
            assert text_position(figure, f"crib-{row.offset}-{j}")[0] == column
    marked = [k for k in found if k.startswith("true-")]
    assert marked == [f"true-{row.offset}" for row in rows if row.true]


def test_reuse_figures_fit_and_keep_margins(check_layout: LayoutCheck) -> None:
    # Property: a blog column, 10 points or more, nothing on the edge.
    r = _rows()
    check_layout(draw_pad_reuse(r))
    check_layout(draw_crib_drag(r.c_xor, CRIB, crib_rows(r.c_xor, CRIB, REUSE_M2)))


def test_only_the_xored_rows_sit_above_each_rule(texts_by_id: TextsById) -> None:
    # Property: the pad stands apart from both blocks, so above each rule
    # are only the two rows XORed into the row below it.
    figure = draw_pad_reuse(_rows())
    found = texts_by_id(figure)
    pad_left = text_position(figure, "pad-0")[0] - 0.5
    pad_right = text_position(figure, "pad-4")[0] + 0.5
    assert pad_left > text_position(figure, "m1-4")[0] + 0.5
    assert pad_right < text_position(figure, "c1-0")[0] - 0.5
    assert found["title-m2"].startswith("$\\oplus\\ m_2$")
    assert found["title-c2"] == "$\\oplus\\ c_2$"
