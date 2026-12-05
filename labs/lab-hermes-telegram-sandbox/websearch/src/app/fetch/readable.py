"""Turns an HTML page into plain text an agent can read."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import override

# Content that is never meant to be read: code, styling, icons, metadata.
_SKIPPED = frozenset({"script", "style", "noscript", "svg", "head", "template"})
# Elements that start a new line of text.
_BLOCKS = frozenset(
    [
        "address",
        "article",
        "aside",
        "blockquote",
        "br",
        "dd",
        "div",
        "dl",
        "dt",
        "figcaption",
        "figure",
        "footer",
        "form",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "hr",
        "li",
        "main",
        "nav",
        "ol",
        "p",
        "pre",
        "section",
        "table",
        "td",
        "th",
        "tr",
        "ul",
    ]
)
_LOOKS_LIKE_HTML = re.compile(r"<[a-zA-Z!/?]")
_WHITESPACE = re.compile(r"\s+")


class _TextExtractor(HTMLParser):
    """Collects visible text, one line per block element."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._pieces: list[str] = []

    @override
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "body":
            # An unclosed <head> must not hide the whole page.
            self._skip_depth = 0
        if tag in _SKIPPED:
            self._skip_depth += 1
        elif tag in _BLOCKS:
            self._pieces.append("\n")

    @override
    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIPPED:
            self._skip_depth = max(0, self._skip_depth - 1)
        elif tag in _BLOCKS:
            self._pieces.append("\n")

    @override
    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._pieces.append(_WHITESPACE.sub(" ", data))

    def text(self) -> str:
        lines = (line.strip() for line in "".join(self._pieces).split("\n"))
        return "\n".join(_WHITESPACE.sub(" ", line) for line in lines if line)


def html_to_text(html: str) -> str:
    """Visible text of an HTML page; text without markup is returned unchanged."""
    if not _LOOKS_LIKE_HTML.search(html):
        return html
    parser = _TextExtractor()
    parser.feed(html)
    parser.close()
    return parser.text()


def clip(text: str, max_chars: int) -> tuple[str, bool]:
    """Cuts text to `max_chars` and says whether anything was cut."""
    return text[:max_chars], len(text) > max_chars
