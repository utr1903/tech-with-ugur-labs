"""Checks that the Caesar and substitution figures draw the lab's letters."""

from __future__ import annotations

import pytest
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from app.figures.alphabet_draw import LABEL_WIDE, draw_caesar, draw_substitution
from app.figures.conftest import LayoutCheck, TextsById, fill_of, text_position
from app.figures.examples import (
    CAESAR_KEY,
    CAESAR_TEXT,
    SUBSTITUTION_SEED,
    SUBSTITUTION_TEXT,
    Lookup,
    caesar_lookup,
    substitution_lookup,
)


def _caesar() -> tuple[Lookup, Figure]:
    lookup = caesar_lookup(CAESAR_TEXT, CAESAR_KEY)
    return lookup, draw_caesar(lookup, CAESAR_KEY)


def _substitution() -> tuple[Lookup, Figure]:
    lookup = substitution_lookup(SUBSTITUTION_TEXT, SUBSTITUTION_SEED)
    return lookup, draw_substitution(lookup)


def _read(found: dict[str, str], name: str, count: int) -> str:
    return "".join(found[f"{name}-{i}"] for i in range(count))


def test_caesar_draws_both_alphabets_and_the_message(texts_by_id: TextsById) -> None:
    # Property: every letter drawn is the lookup's own, in order.
    lookup, figure = _caesar()
    found = texts_by_id(figure)
    assert _read(found, "x", 26) == lookup.plain
    assert _read(found, "y", 26) == lookup.cipher
    assert [found[f"num-{j}"] for j in range(26)] == [str(j) for j in range(26)]
    assert _read(found, "m", 12) == lookup.message
    assert _read(found, "c", 12) == lookup.encrypted


def test_caesar_marks_where_the_shift_wraps_past_z() -> None:
    # Property: the wrap label sits on the column where y becomes A again.
    lookup, figure = _caesar()
    wrap_x, _ = text_position(figure, "wrap")
    assert wrap_x == LABEL_WIDE + lookup.cipher.index("A")


def test_substitution_draws_the_table_and_the_message(
    texts_by_id: TextsById,
) -> None:
    # Property: every letter drawn is the lookup's own, in order.
    lookup, figure = _substitution()
    found = texts_by_id(figure)
    assert _read(found, "x", 26) == lookup.plain
    assert _read(found, "pi", 26) == lookup.cipher
    assert _read(found, "m", 9) == lookup.message
    assert _read(found, "c", 9) == lookup.encrypted


def test_substitution_brackets_the_double_letters(texts_by_id: TextsById) -> None:
    # Property: SS -> UU and OO -> HH are bracketed under positions 4-5 and 6-7.
    lookup, figure = _substitution()
    for gid, left in (("double-0", 4), ("double-1", 6)):
        line = next(x for x in figure.findobj(Line2D) if x.get_gid() == gid)
        box = line.get_path().get_extents()
        assert (box.x0 + box.x1) / 2 == pytest.approx(LABEL_WIDE + left + 1)
    note = texts_by_id(figure)["double-note"]
    assert note == "SS → UU and OO → HH: same letter, same disguise"
    assert lookup.encrypted[4:8] == "UUHH"


def test_only_the_columns_the_message_uses_are_tinted() -> None:
    # Property: a tinted column is exactly a letter of the message.
    for (lookup, figure), lower in ((_caesar(), "y"), (_substitution(), "pi")):
        for j, letter in enumerate(lookup.plain):
            used = letter in lookup.message
            for name in ("x", lower):
                assert (fill_of(figure, f"{name}-{j}") is not None) == used


def test_rows_run_from_input_down_to_result() -> None:
    # Property: x above its image, the image above m, m above c.
    for (_, figure), lower in ((_caesar(), "y"), (_substitution(), "pi")):
        heights = [text_position(figure, f"{n}-0")[1] for n in ("x", lower, "m", "c")]
        assert heights == sorted(heights, reverse=True)


def test_both_figures_fit_and_stay_legible(check_layout: LayoutCheck) -> None:
    # Property: within 8 in, no font under 10 pt, margins kept.
    check_layout(_caesar()[1])
    check_layout(_substitution()[1])
