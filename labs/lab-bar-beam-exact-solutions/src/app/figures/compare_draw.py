"""Lecture step 4: the two beam theories side by side, over the slenderness.

Both figures use the cantilever with a tip force. The first draws
w(x) / w_EB(L) for a stocky (L/h = 2) and a slender (L/h = 10) member,
deflection downward as z points down. The second draws the tip ratio
w_T(L) / w_EB(L) over L/h on a log axis: the closed form
1 + (1 + nu) / (2 kappa) (h / L)^2 as a line, the ratio of the two
exact solutions as markers.
"""

from __future__ import annotations

from typing import Literal

from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.text import Text

from app.compare.slenderness import SWEEP, closed_form_ratio, section_at
from app.figures.curves import sample
from app.figures.parts import BLUE, GREY, INK, MATH_FONTS, ORANGE, TEXT_FONT
from app.figures.svg import new_figure
from app.reference.section import REFERENCE

CASE = "beam-cantilever-tip-force"
WIDTH_INCHES = 8.0
_POINTS = 11
_THEORIES = (("EB", "euler-bernoulli", BLUE, "-"), ("T", "timoshenko", ORANGE, "--"))
_NAMES = {"EB": "Euler-Bernoulli", "T": "Timoshenko"}
type _Corner = Literal["upper right", "lower left"]


def _styled(*texts: Text) -> None:
    """Names the text and maths fonts and the size on every text given."""
    for text in texts:
        text.set_fontfamily(TEXT_FONT)
        text.set_math_fontfamily(MATH_FONTS)
        text.set_fontsize(_POINTS)


def _ticks(axis: Axes, xs: list[float], ys: list[float]) -> None:
    """Sets fixed ticks with fixed labels, each in the named font."""
    axis.set_xticks(xs, [f"{x:g}" for x in xs])
    axis.set_yticks(ys, [f"{y:g}" for y in ys])
    axis.set_xticks([], minor=True)
    axis.set_yticks([], minor=True)
    _styled(*axis.get_xticklabels(), *axis.get_yticklabels())


def _legend(axis: Axes, loc: _Corner) -> None:
    """A frameless legend in the named font."""
    axis.legend(loc=loc, frameon=False, prop={"family": TEXT_FONT, "size": _POINTS})


def _cantilever(axis: Axes, slenderness: float) -> None:
    """Draws w / w_EB(L) of both theories for one slenderness."""
    section = section_at(slenderness)
    curves = [sample(CASE, theory, "w", section) for _, theory, _, _ in _THEORIES]
    tip = curves[0].ys[-1]
    for (tag, _, colour, style), curve in zip(_THEORIES, curves, strict=True):
        axis.plot(
            [x / section.length for x in curve.xs],
            [y / tip for y in curve.ys],
            color=colour,
            ls=style,
            lw=1.8,
            label=_NAMES[tag],
            gid=f"curve-{slenderness:g}-{tag}",
        )
    ratio = curves[1].ys[-1] / tip
    tip_note = axis.annotate(
        f"at the tip, T / EB = {ratio:.3f}",
        (1.0, ratio),
        xytext=(0.04, 1.25),
        # The leader starts at the text's right end, so it never crosses it.
        arrowprops={"arrowstyle": "-", "color": GREY, "lw": 1.0, "relpos": (1.0, 0.5)},
        color=INK,
        gid=f"tip-{slenderness:g}",
    )
    _styled(tip_note)
    # z points down, so the deflection is drawn downward.
    # A little room round the curves, so none touches the frame.
    axis.set_xlim(-0.05, 1.05)
    axis.set_ylim(1.35, -0.12)
    _ticks(axis, [0, 0.5, 1], [0, 0.5, 1])
    _styled(axis.set_title(f"$L/h = {slenderness:g}$"))
    _styled(axis.set_xlabel("$x/L$"))


def draw_short_slender() -> Figure:
    """Draws the tip-loaded cantilever at L/h = 2 and L/h = 10."""
    figure = new_figure(WIDTH_INCHES, 3.6)
    for i, slenderness in enumerate((2.0, 10.0)):
        axis = figure.add_axes((0.11 + 0.47 * i, 0.16, 0.4, 0.7))
        _cantilever(axis, slenderness)
        if i == 0:
            _styled(axis.set_ylabel(r"$w(x) / w_\mathrm{EB}(L)$, drawn down"))
            _legend(axis, "upper right")
    return figure


def _closed_form(slenderness: float) -> float:
    """The reference section's tip ratio from the closed form."""
    return closed_form_ratio(
        slenderness, poisson=REFERENCE.poisson, shear_factor=REFERENCE.shear_factor
    )


def _solved(slenderness: float) -> float:
    """w_T(L) / w_EB(L) of the two exact solutions, from the answer key."""
    section = section_at(slenderness)
    euler, timoshenko = (
        sample(CASE, theory, "w", section, points=2).ys[-1]
        for _, theory, _, _ in _THEORIES
    )
    return timoshenko / euler


def draw_ratio() -> Figure:
    """Draws w_T(L) / w_EB(L) over L/h: closed form line, solved markers."""
    figure = new_figure(WIDTH_INCHES, 4.0)
    axis = figure.add_axes((0.11, 0.15, 0.85, 0.72))
    axis.set_xscale("log")
    # Evenly spaced on the log axis, from L/h = 1 to 100.
    line = [10 ** (2 * i / 200) for i in range(201)]
    axis.plot(
        line,
        [_closed_form(s) for s in line],
        color=BLUE,
        lw=1.8,
        label="closed form",
        gid="closed-form",
    )
    axis.plot(
        [float(s) for s in SWEEP],
        [_solved(s) for s in SWEEP],
        ls="none",
        marker="o",
        color=ORANGE,
        label="exact solutions",
        gid="solved",
    )
    for slenderness, offset in ((2.0, (4.0, 1.35)), (10.0, (16.0, 1.2))):
        ratio = _closed_form(slenderness)
        worked = axis.annotate(
            f"$L/h = {slenderness:g}$: {ratio:.3f}",
            (slenderness, ratio),
            xytext=offset,
            arrowprops={"arrowstyle": "-", "color": GREY, "lw": 1.0},
            color=INK,
            gid=f"worked-{slenderness:g}",
        )
        _styled(worked)
    # The slender limit, ratio 1, drawn inside the frame.
    axis.plot([0.9, 115], [1.0, 1.0], color=GREY, lw=0.8, ls=":", gid="limit")
    axis.set_xlim(0.8, 130)
    axis.set_ylim(0.95, 1.85)
    _ticks(axis, [1, 2, 5, 10, 20, 50, 100], [1.0, 1.2, 1.4, 1.6, 1.8])
    _styled(axis.set_xlabel("slenderness $L/h$ (log scale)"))
    _styled(axis.set_ylabel(r"$w_\mathrm{T}(L) / w_\mathrm{EB}(L)$"))
    title = "Cantilever with a tip force: Timoshenko over Euler-Bernoulli"
    _styled(axis.set_title(title))
    _legend(axis, "upper right")
    return figure
