"""Helpers the figure tests share: reading what a figure wrote, by id."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from matplotlib.figure import Figure
from matplotlib.text import Text

type TextsById = Callable[[Figure], dict[str, str]]
type FontSizes = Callable[[Figure], list[float]]


def _texts(figure: Figure) -> dict[str, str]:
    """Returns every text that carries an id, keyed by that id."""
    found: dict[str, str] = {}
    for text in figure.findobj(Text):
        gid = text.get_gid()
        if gid:
            found[gid] = text.get_text()
    return found


def _font_sizes(figure: Figure) -> list[float]:
    """Returns the size of every text the figure shows."""
    return [float(t.get_fontsize()) for t in figure.findobj(Text) if t.get_text()]


@pytest.fixture
def texts_by_id() -> TextsById:
    """The texts of a figure by id, as the drawing tests read them."""
    return _texts


@pytest.fixture
def font_sizes() -> FontSizes:
    """The font sizes of a figure's texts."""
    return _font_sizes
