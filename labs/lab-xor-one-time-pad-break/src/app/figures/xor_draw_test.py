"""Checks that the XOR and one-time pad figures draw the lab's own bytes."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from matplotlib import rc_context
from matplotlib.figure import Figure

from app.figures.conftest import LayoutCheck, TextsById, text_position
from app.figures.examples import BYTE_PAIR, OTP_MESSAGE, OTP_PAD, xor_rows
from app.figures.svg import write_svg
from app.figures.xor_draw import draw_pad_message, draw_xor_byte
from app.logging_setup import Logger


def _byte_figure() -> Figure:
    """Draws the byte figure of the hand example."""
    return draw_xor_byte(xor_rows(*BYTE_PAIR))


def _pad_figure() -> Figure:
    """Draws the pad figure of the hand example."""
    return draw_pad_message(xor_rows(OTP_MESSAGE, OTP_PAD))


def test_the_byte_figure_draws_each_row_msb_first(texts_by_id: TextsById) -> None:
    # Property: n, w and w XOR n, bit by bit, most significant first.
    rows = xor_rows(*BYTE_PAIR)
    found = texts_by_id(draw_xor_byte(rows))
    named = (("k", rows.keystream), ("m", rows.plaintext), ("c", rows.ciphertext))
    for name, data in named:
        assert "".join(found[f"{name}-{b}"] for b in range(8)) == f"{data[0]:08b}"


def test_the_pad_figure_draws_every_byte_and_the_text_it_spells(
    texts_by_id: TextsById,
) -> None:
    # Property: hex cells are the lab's bytes; the ciphertext reads as text.
    rows = xor_rows(OTP_MESSAGE, OTP_PAD)
    found = texts_by_id(draw_pad_message(rows))
    named = (("k", rows.keystream), ("m", rows.plaintext), ("c", rows.ciphertext))
    for name, data in named:
        assert [found[f"{name}-{i}"] for i in range(18)] == [f"{x:02x}" for x in data]
    assert "".join(found[f"mchar-{i}"] for i in range(18)) == "hit␣the␣bull's␣eye"
    assert "".join(found[f"cchar-{i}"] for i in range(18)) == "the␣kid␣don't␣play"


def test_rows_run_key_message_result_and_left_to_right() -> None:
    # Property: the pad on top, then the message, then the result; byte 0 left.
    byte = draw_xor_byte(xor_rows(*BYTE_PAIR))
    pad = draw_pad_message(xor_rows(OTP_MESSAGE, OTP_PAD))
    for figure, first, last in ((byte, "0", "7"), (pad, "0", "17")):
        heights = [text_position(figure, f"{r}-{first}")[1] for r in "kmc"]
        assert heights == sorted(heights, reverse=True)
        assert (
            text_position(figure, f"m-{first}")[0]
            < text_position(figure, f"m-{last}")[0]
        )


def test_xor_figures_fit_and_keep_margins(check_layout: LayoutCheck) -> None:
    # Property: a blog column, 10 points or more, nothing on the edge.
    check_layout(draw_xor_byte(xor_rows(*BYTE_PAIR)))
    check_layout(draw_pad_message(xor_rows(OTP_MESSAGE, OTP_PAD)))


def test_outside_font_settings_do_not_change_the_files(
    tmp_path: Path, log: Logger
) -> None:
    # Property: a matplotlibrc with other fonts leaves the bytes unchanged.
    drawings: tuple[tuple[str, Callable[[], Figure]], ...] = (
        ("byte", _byte_figure),
        ("pad", _pad_figure),
    )
    for name, draw in drawings:
        write_svg(draw(), tmp_path / "a" / f"{name}.svg", log=log)
        with rc_context({"font.family": ["serif"], "mathtext.fontset": "cm"}):
            write_svg(draw(), tmp_path / "b" / f"{name}.svg", log=log)
        first = (tmp_path / "a" / f"{name}.svg").read_bytes()
        assert (tmp_path / "b" / f"{name}.svg").read_bytes() == first


def test_the_byte_figure_names_its_rows_as_the_notation_table(
    texts_by_id: TextsById,
) -> None:
    # Property: k, the key, on top; then the message m; the result is c.
    found = texts_by_id(_byte_figure())
    assert found["title-k"] == "$k$"
    assert found["title-m"] == "$\\oplus\\ m$"
    assert found["title-c"] == "$c = m \\oplus k$"
