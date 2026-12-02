from __future__ import annotations

import pytest

from app.errors import HermesError
from app.hermes.sse import parse_events


def test_parse_events_skips_keepalive_and_closed() -> None:
    lines = [
        ": open",
        "",
        "id: 0",
        'data: {"event": "tool.started", "seq": 0}',
        "",
        ": keepalive",
        "id: 1",
        'data:{"event": "run.completed", "seq": 1}',
        "",
        ": stream closed",
    ]

    assert list(parse_events(lines)) == [
        {"event": "tool.started", "seq": 0},
        {"event": "run.completed", "seq": 1},
    ]


def test_parse_events_rejects_malformed_data() -> None:
    with pytest.raises(HermesError):
        list(parse_events(["data: {not json"]))


def test_parse_events_skips_non_object_data() -> None:
    assert list(parse_events(["data: [1, 2]", "data: 3"])) == []
