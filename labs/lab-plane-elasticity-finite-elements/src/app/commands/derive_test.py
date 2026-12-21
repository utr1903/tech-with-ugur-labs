"""Tests for the derive command."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.derive.topics import TOPICS
from app.settings import Settings


def test_no_topic_lists_the_topics(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: exit 0, one heading line ending in ':' then one topic name per line.
    assert invoke(settings, "derive") == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].endswith(":")
    assert tuple(lines[1:]) == tuple(TOPICS)


def test_a_topic_prints_in_both_formats(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: text has no `$$`; latex has display blocks; both exit 0.
    assert invoke(settings, "derive", "shape-t3") == 0
    assert "$$" not in capsys.readouterr().out
    assert invoke(settings, "derive", "shape-t3", "--format", "latex") == 0
    assert "$$" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("argv", "named"),
    [
        (("gauss-9",), "gauss-triangle-3"),
        (("strain", "--format", "pdf"), "text, latex"),
    ],
)
def test_derive_rejects_unknown_topic_and_format(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    argv: tuple[str, ...],
    named: str,
) -> None:
    # Property: a missing value is one plain line naming the valid ones, exit 1.
    assert invoke(settings, "derive", *argv) == 1
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 1
    assert named in out
    assert "Traceback" not in out
