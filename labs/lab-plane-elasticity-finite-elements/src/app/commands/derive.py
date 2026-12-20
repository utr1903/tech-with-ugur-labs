"""Lecture: every derivation step: one derivation printed, as text or LaTeX.

app derive [TOPIC] [--format text|latex]
"""

from __future__ import annotations

import argparse

from app.commands.render import Subparsers
from app.derive.topics import FORMATS, TOPICS, topic_named
from app.errors import TopicError
from app.logging_setup import Logger
from app.output import write_line
from app.render.latex import render_latex
from app.render.text import render_text
from app.settings import Settings


def register(subparsers: Subparsers) -> None:
    """Adds the `derive` command to the entrypoint's parser."""
    parser = subparsers.add_parser("derive", help="Print one derivation step by step")
    parser.add_argument("topic", nargs="?", help="a topic name; none lists them")
    parser.add_argument("--format", default="text", help="text or latex")
    parser.set_defaults(run=run)


def run(args: argparse.Namespace, *, settings: Settings, log: Logger) -> None:
    """Lists the topics, or prints one derivation as text or LaTeX."""
    if args.topic is None:
        write_line("Topics (name one after `derive`):")
        for name in TOPICS:
            write_line(name)
        return
    derive = topic_named(args.topic)
    if args.format not in FORMATS:
        raise TopicError(
            f"unknown format {args.format!r}; valid formats: {', '.join(FORMATS)}"
        )
    log.info(
        "Deriving one topic.", topic=args.topic, output_dir=str(settings.output_dir)
    )
    derivation = derive()
    render = render_latex if args.format == "latex" else render_text
    write_line(render(derivation).rstrip("\n"))
