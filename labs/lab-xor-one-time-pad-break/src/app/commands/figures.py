"""`make figures`: draws the README's figures of XOR and the one-time pad.

The figures show the hand examples, computed by the lab's own XOR,
never typed in. The files come out the same on every run, so the
end-to-end check compares them with the copies in images/.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable

from matplotlib.figure import Figure

from app.commands.render import Subparsers, labelled
from app.figures.cycle_draw import draw_key_cycle
from app.figures.examples import (
    BYTE_PAIR,
    CRIB,
    CYCLE_KEY,
    CYCLE_TEXT,
    OTP_MESSAGE,
    OTP_PAD,
    REUSE_M1,
    REUSE_M2,
    REUSE_PAD,
    crib_rows,
    cycle_rows,
    reuse_rows,
    xor_rows,
)
from app.figures.reuse_draw import draw_crib_drag, draw_pad_reuse
from app.figures.svg import write_svg
from app.figures.xor_draw import draw_pad_message, draw_xor_byte
from app.logging_setup import Logger
from app.output import write_line
from app.settings import Settings

FIGURE_FILES = (
    "xor-byte.svg",
    "otp-message.svg",
    "pad-reuse.svg",
    "crib-drag.svg",
    "key-cycle.svg",
)


def register(subparsers: Subparsers) -> None:
    """Adds `app figures` to the parser."""
    parser = subparsers.add_parser(
        "figures", help="draw the README's figures of XOR and the one-time pad"
    )
    parser.set_defaults(run=run)


def _crib_drag() -> Figure:
    """Draws the crib slid over c_1 XOR c_2 of the reuse example."""
    reuse = reuse_rows(REUSE_M1, REUSE_M2, REUSE_PAD)
    return draw_crib_drag(reuse.c_xor, CRIB, crib_rows(reuse.c_xor, CRIB, REUSE_M2))


def _drawings() -> tuple[Callable[[], Figure], ...]:
    """Returns how to draw each figure, in the order of FIGURE_FILES."""
    return (
        lambda: draw_xor_byte(xor_rows(*BYTE_PAIR)),
        lambda: draw_pad_message(xor_rows(OTP_MESSAGE, OTP_PAD)),
        lambda: draw_pad_reuse(reuse_rows(REUSE_M1, REUSE_M2, REUSE_PAD)),
        _crib_drag,
        lambda: draw_key_cycle(cycle_rows(CYCLE_TEXT, CYCLE_KEY), len(CYCLE_KEY)),
    )


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Draws every figure into the output folder and names each file."""
    log.info("Drawing figures...", command=args.command)
    write_line("Figures of the hand examples, drawn by the lab's own XOR")
    for name, draw in zip(FIGURE_FILES, _drawings(), strict=True):
        path = settings.output_dir / name
        write_svg(draw(), path, log=log)
        labelled("figure", str(path))
