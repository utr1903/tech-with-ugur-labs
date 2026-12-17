"""Checks that the LFSR figures draw the generator's own bits."""

from __future__ import annotations

from app.figures.conftest import FontSizes, TextsById
from app.figures.examples import (
    LFSR_EXAMPLE,
    LFSR_PLAINTEXT,
    lfsr_frames,
    xor_rows,
)
from app.figures.lfsr_draw import draw_lfsr_steps, draw_lfsr_xor
from app.generators.lfsr import lfsr_bytes

MAX_WIDTH_INCHES = 8
MIN_FONT_POINTS = 10


def test_the_register_figure_draws_the_generator_bits(
    texts_by_id: TextsById,
) -> None:
    # Property: every cell, output and new bit is the frame's own value.
    frames = lfsr_frames(LFSR_EXAMPLE, 4)
    found = texts_by_id(draw_lfsr_steps(frames))
    for f in frames:
        drawn = [found[f"cell-{f.step}-{r}"] for r in range(4)]
        assert drawn == [str(b) for b in f.cells]
        assert found[f"out-{f.step}"] == str(f.output_bit)
        assert found[f"new-{f.step}"] == str(f.feedback_bit)


def test_tap_cells_are_marked_in_text(texts_by_id: TextsById) -> None:
    # Property: a tap is named, not only coloured, in every frame.
    frames = lfsr_frames(LFSR_EXAMPLE, 4)
    found = texts_by_id(draw_lfsr_steps(frames))
    for f in frames:
        marks = {k for k in found if k.startswith(f"tap-{f.step}-")}
        assert marks == {f"tap-{f.step}-0", f"tap-{f.step}-1"}
    # tau_j taps cell L - j: cell 0 is tau_4, cell 1 is tau_3.
    assert "4" in found["tap-0-0"]
    assert "3" in found["tap-0-1"]


def test_the_xor_figure_draws_bytes_msb_first(texts_by_id: TextsById) -> None:
    # Property: each row reads as its bytes, most significant bit first.
    rows = xor_rows(LFSR_PLAINTEXT, lfsr_bytes(LFSR_EXAMPLE, 0, 2))
    found = texts_by_id(draw_lfsr_xor(rows))
    named = (("m", rows.plaintext), ("z", rows.keystream), ("c", rows.ciphertext))
    for name, data in named:
        for i, byte in enumerate(data):
            bits = "".join(found[f"{name}-{i}-{b}"] for b in range(8))
            assert bits == f"{byte:08b}"


def test_lfsr_figures_fit_a_column_and_stay_legible(font_sizes: FontSizes) -> None:
    # Property: scaled to a blog column, no text drops below 10 points.
    rows = xor_rows(LFSR_PLAINTEXT, lfsr_bytes(LFSR_EXAMPLE, 0, 2))
    for figure in (draw_lfsr_steps(lfsr_frames(LFSR_EXAMPLE, 4)), draw_lfsr_xor(rows)):
        assert figure.get_figwidth() <= MAX_WIDTH_INCHES
        assert min(font_sizes(figure)) >= MIN_FONT_POINTS
