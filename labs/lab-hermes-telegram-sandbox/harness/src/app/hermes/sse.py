"""Parse the server-sent event stream of a Hermes run."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator

from app.errors import HermesError


def parse_events(lines: Iterable[str]) -> Iterator[dict[str, object]]:
    """Yields the JSON object of every `data:` line.

    Comments (`: open`, `: keepalive`, `: stream closed`), `id:` lines and
    blank separators carry nothing the harness needs and are skipped.
    """
    for line in lines:
        if not line.startswith("data:"):
            continue
        payload = line.removeprefix("data:").strip()
        try:
            event = json.loads(payload)
        except json.JSONDecodeError as err:
            raise HermesError(f"malformed event data: {payload[:80]!r}") from err
        if isinstance(event, dict):
            yield event
