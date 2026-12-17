"""Checks that the Vigenère figures draw the lab's letters and key positions."""

from __future__ import annotations

from matplotlib.colors import to_rgba
from matplotlib.figure import Figure

from app.figures.conftest import LayoutCheck, TextsById, fill_of, text_position
from app.figures.examples import (
    VIGENERE_KEY,
    VIGENERE_TEXT,
    VigenereRows,
    vigenere_columns,
    vigenere_rows,
)
from app.figures.parts import KEY_COLOURS, TINT
from app.figures.vigenere_draw import (
    LABEL_WIDE,
    draw_vigenere_columns,
    draw_vigenere_key,
)

_L = len(VIGENERE_KEY)


def _key() -> tuple[VigenereRows, Figure]:
    rows = vigenere_rows(VIGENERE_TEXT, VIGENERE_KEY)
    return rows, draw_vigenere_key(rows, _L)


def _columns() -> Figure:
    return draw_vigenere_columns(vigenere_columns(_key()[0], _L))


def test_the_key_figure_draws_every_row(texts_by_id: TextsById) -> None:
    # Property: m, the repeated key and c are the lab's own letters.
    rows, figure = _key()
    found = texts_by_id(figure)
    size = len(rows.plaintext)
    for name, letters in (
        ("m", rows.plaintext),
        ("k", rows.keystream),
        ("c", rows.ciphertext),
    ):
        assert "".join(found[f"{name}-{i}"] for i in range(size)) == letters
    assert [found[f"i-{i}"] for i in range(size)] == [str(i) for i in range(size)]


def test_key_and_result_share_the_tint_of_the_key_position() -> None:
    # Property: the colour of c_i says which key letter shifted it.
    rows, figure = _key()
    for i, p in enumerate(rows.positions):
        tint = to_rgba(KEY_COLOURS[p], TINT)
        assert fill_of(figure, f"k-{i}") == tint
        assert fill_of(figure, f"c-{i}") == tint
        assert fill_of(figure, f"m-{i}") is None


def test_a_bracket_spans_each_full_period(texts_by_id: TextsById) -> None:
    # Property: periods start at i = 0 and i = 5; the last two letters
    # are not a full period and get no bracket.
    _, figure = _key()
    found = texts_by_id(figure)
    assert sorted(g for g in found if g.startswith("period-")) == [
        "period-0",
        "period-1",
    ]
    for n in range(2):
        x, _ = text_position(figure, f"period-{n}")
        assert x == LABEL_WIDE + n * _L + _L / 2


def test_rows_run_from_m_down_to_c() -> None:
    # Property: m above the key, the key above c.
    _, figure = _key()
    heights = [text_position(figure, f"{n}-0")[1] for n in ("m", "k", "c")]
    assert heights == sorted(heights, reverse=True)


def test_the_columns_figure_draws_five_caesars(texts_by_id: TextsById) -> None:
    # Property: each row is one key position, its letters before and after.
    columns = vigenere_columns(_key()[0], _L)
    figure = draw_vigenere_columns(columns)
    found = texts_by_id(figure)
    for column in columns:
        p, size = column.position, len(column.plain)
        assert "".join(found[f"pm-{p}-{j}"] for j in range(size)) == column.plain
        assert "".join(found[f"pc-{p}-{j}"] for j in range(size)) == column.cipher
        for j in range(size):
            assert fill_of(figure, f"pc-{p}-{j}") == to_rgba(KEY_COLOURS[p], TINT)
    titles = [found[f"title-{p}"] for p in range(_L)]
    for title, (letter, shift) in zip(
        titles, (("L", 11), ("E", 4), ("M", 12), ("O", 14), ("N", 13)), strict=True
    ):
        assert f"= {letter}" in title and f"shift {shift}" in title
    assert found["pc-2-0"] + found["pc-2-1"] == "FF"
    assert found["idx-0"] == "$i$ = 0, 5, 10"


def test_both_figures_fit_and_stay_legible(check_layout: LayoutCheck) -> None:
    # Property: within 8 in, no font under 10 pt, margins kept.
    check_layout(_key()[1])
    check_layout(_columns())
