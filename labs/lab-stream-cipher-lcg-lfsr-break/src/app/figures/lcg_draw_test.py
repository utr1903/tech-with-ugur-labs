"""Checks that the LCG figure draws the generator's own states and bytes."""

from __future__ import annotations

from app.figures.conftest import FontSizes, TextsById
from app.figures.examples import LCG_EXAMPLE, LCG_PLAINTEXT, lcg_steps, xor_rows
from app.figures.lcg_draw import EXPANDED_OFFSET, draw_lcg_words
from app.generators.lcg import lcg_bytes

MAX_WIDTH_INCHES = 8
MIN_FONT_POINTS = 10


def _figure_texts(texts_by_id: TextsById) -> dict[str, str]:
    """Returns the texts of the figure of the hand example, by id."""
    rows = xor_rows(LCG_PLAINTEXT, lcg_bytes(LCG_EXAMPLE, 0, 8))
    return texts_by_id(draw_lcg_words(LCG_EXAMPLE, lcg_steps(LCG_EXAMPLE, 2), rows))


def test_the_chain_and_words_come_from_the_generator(texts_by_id: TextsById) -> None:
    # Property: states, sums, keystream bytes and ciphertext are the lab's own.
    found = _figure_texts(texts_by_id)
    steps = lcg_steps(LCG_EXAMPLE, 2)
    assert [found[f"state-{i}"] for i in range(3)] == ["7", "6", "1"]
    for s in steps:
        assert found[f"sum-{s.index}"] == f"5·{s.before} + 3 = {s.product_sum}"
    words = [found[f"word-{w}-{b}"] for w in range(2) for b in range(4)]
    assert words == [f"{x:02x}" for x in lcg_bytes(LCG_EXAMPLE, 0, 8)]
    rows = xor_rows(LCG_PLAINTEXT, lcg_bytes(LCG_EXAMPLE, 0, 8))
    assert [found[f"m-{o}"] for o in range(8)] == [f"{x:02x}" for x in rows.plaintext]
    assert [found[f"c-{o}"] for o in range(8)] == [f"{x:02x}" for x in rows.ciphertext]


def test_the_expanded_byte_is_offset_3_in_bits(texts_by_id: TextsById) -> None:
    # Property: 6d XOR 06 = 6b, drawn bit by bit, most significant first.
    found = _figure_texts(texts_by_id)
    assert EXPANDED_OFFSET == 3
    expected = {"z": 0x06, "m": 0x6D, "c": 0x6B}
    for row, byte in expected.items():
        assert "".join(found[f"bit-{row}-{b}"] for b in range(8)) == f"{byte:08b}"


def test_lcg_figure_fits_a_column_and_stays_legible(font_sizes: FontSizes) -> None:
    # Property: scaled to a blog column, no text drops below 10 points.
    rows = xor_rows(LCG_PLAINTEXT, lcg_bytes(LCG_EXAMPLE, 0, 8))
    figure = draw_lcg_words(LCG_EXAMPLE, lcg_steps(LCG_EXAMPLE, 2), rows)
    assert figure.get_figwidth() <= MAX_WIDTH_INCHES
    assert min(font_sizes(figure)) >= MIN_FONT_POINTS
