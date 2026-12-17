"""`make figures`: draws the README's figures of the LCG and the LFSR.

The figures show the hand examples, computed by the lab's own
generators, never typed in. The files come out the same on every run,
so the end-to-end check compares them with the copies in images/.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable

from matplotlib.figure import Figure

from app.commands.render import Subparsers, labelled
from app.figures.examples import (
    LCG_EXAMPLE,
    LCG_PLAINTEXT,
    LFSR_EXAMPLE,
    LFSR_PLAINTEXT,
    lcg_steps,
    lfsr_frames,
    xor_rows,
)
from app.figures.lcg_draw import draw_lcg_words
from app.figures.lfsr_draw import draw_lfsr_steps, draw_lfsr_xor
from app.figures.svg import write_svg
from app.generators.lcg import lcg_bytes
from app.generators.lfsr import LfsrKey, lfsr_bits, lfsr_bytes
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings

FIGURE_FILES = ("lcg-words.svg", "lfsr-steps.svg", "lfsr-xor.svg")
# How many LCG steps and LFSR frames the figures show.
LCG_STEPS = 2
LFSR_FRAMES = 4


def register(subparsers: Subparsers) -> None:
    """Adds `app figures` to the parser."""
    parser = subparsers.add_parser(
        "figures", help="draw the README's figures of the LCG and the LFSR"
    )
    parser.set_defaults(run=run)


def _polynomial(key: LfsrKey) -> str:
    """Returns T(X) as text, such as 1 + X^3 + X^4."""
    terms = ["1"]
    terms += [
        "X" if j == 1 else f"X^{j}"
        for j in range(1, key.length + 1)
        if key.polynomial >> j & 1
    ]
    return " + ".join(terms)


def _drawings() -> tuple[Callable[[], Figure], ...]:
    """Returns how to draw each figure, in the order of FIGURE_FILES."""
    lcg_rows = xor_rows(LCG_PLAINTEXT, lcg_bytes(LCG_EXAMPLE, 0, 4 * LCG_STEPS))
    lfsr_rows = xor_rows(
        LFSR_PLAINTEXT, lfsr_bytes(LFSR_EXAMPLE, 0, len(LFSR_PLAINTEXT))
    )
    return (
        lambda: draw_lcg_words(
            LCG_EXAMPLE, lcg_steps(LCG_EXAMPLE, LCG_STEPS), lcg_rows
        ),
        lambda: draw_lfsr_steps(lfsr_frames(LFSR_EXAMPLE, LFSR_FRAMES)),
        lambda: draw_lfsr_xor(lfsr_rows),
    )


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Draws every figure into the output folder and names the examples."""
    log.info("Drawing figures...", command=args.command)
    lcg, lfsr = LCG_EXAMPLE, LFSR_EXAMPLE
    start = " ".join(str(b) for b in lfsr_bits(lfsr, 0, lfsr.length))
    write_line("Figures of the hand examples, drawn by the lab's own generators")
    labelled(
        "LCG",
        f"alpha = {lcg.multiplier}, beta = {lcg.increment}, "
        f"mu = {lcg.modulus}, rho_0 = {lcg.start}",
    )
    labelled(
        "LFSR",
        f"L = {lfsr.length}, T(X) = {_polynomial(lfsr)}, "
        f"sigma_0..sigma_{lfsr.length - 1} = {start}",
    )
    for name, draw in zip(FIGURE_FILES, _drawings(), strict=True):
        path = settings.output_dir / name
        write_svg(draw(), path, log=log)
        labelled("figure", str(path))
