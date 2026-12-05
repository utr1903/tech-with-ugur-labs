"""Find the URLs in a model's answer and in tool results, and compare them."""

from __future__ import annotations

import re
from collections.abc import Iterable
from urllib.parse import urlsplit, urlunsplit

# Stops at whitespace, quotes, brackets and the markup that wraps a link in
# Markdown or JSON: `[text](url)`, `<url>`, `` `url` ``, `"url"`.
_URL = re.compile(r"""https?://[^\s<>"'`()\[\]{}|\\^]+""", re.IGNORECASE)
# Sentence punctuation and Markdown emphasis that can trail a bare link.
_TRAILING = ".,;:!?*_~"


def normalise_url(raw: str) -> str | None:
    """Lower-cases scheme and host and drops trailing slashes; None if no host."""
    parts = urlsplit(raw.rstrip(_TRAILING))
    if not parts.netloc:
        return None
    path = parts.path.rstrip("/")
    return urlunsplit(
        (parts.scheme.lower(), parts.netloc.lower(), path, parts.query, parts.fragment)
    )


def extract_urls(text: str) -> frozenset[str]:
    """Every http(s) URL in `text`, normalised so the same link compares equal."""
    found = (normalise_url(match) for match in _URL.findall(text))
    return frozenset(url for url in found if url)


def answer_cites_result(answer: str, tool_texts: Iterable[str]) -> bool:
    """True if the answer names at least one URL that a tool result contains."""
    seen: set[str] = set()
    for text in tool_texts:
        seen |= extract_urls(text)
    return not extract_urls(answer).isdisjoint(seen)
