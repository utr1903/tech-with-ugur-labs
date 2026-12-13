"""Checks for Eve's two attacks on the restarted pad, run through the commands."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.attacks.findings import ColumnFinding, CribFinding, read_finding
from app.commands.invoke import Invoke
from app.keys.messages import crib_truth, read_source, select_messages
from app.logging_setup import Logger
from app.settings import Settings
from app.tuning import MIN_COLUMN_ACCURACY

_SEED = 3


def _sent(live: Settings, invoke: Invoke) -> None:
    """Draws keys for _SEED and sends the restart session."""
    assert invoke(live, "keys", "--seed", str(_SEED)) == 0
    assert invoke(live, "send", "restart") == 0


def _truth(messages_file: Path) -> tuple[bytes, ...]:
    """The restart messages, which only the test may know."""
    return select_messages(read_source(messages_file), seed=_SEED, session="restart")


@pytest.mark.parametrize(
    "argv",
    [
        ("break", "cribdrag"),
        ("break", "restart"),
        ("cribdrag", "--crib", " Elizabeth "),
    ],
)
def test_without_a_restart_capture_one_line_says_what_to_run(
    argv: tuple[str, ...],
    settings: Settings,
    invoke: Invoke,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: no capture gives one reader line naming `make restart`.
    assert invoke(settings, *argv) == 1
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 1, out
    assert "make restart" in out


def test_break_cribdrag_finds_the_phrase_and_writes_a_finding(
    live: Settings,
    invoke: Invoke,
    log: Logger,
    messages_file: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: the true crib is placed at its true offset and the output
    # says which message the revealed text belongs to.
    _sent(live, invoke)
    capsys.readouterr()
    assert invoke(live, "break", "cribdrag") == 0
    out = capsys.readouterr().out
    pair = _truth(messages_file)[:2]
    truth = crib_truth(*pair)
    assert truth is not None
    finding = read_finding("cribdrag", live.findings_dir, log=log)
    assert isinstance(finding, CribFinding)
    top = next(p for p in finding.placements if p.crib == truth.crib)
    assert top.offset == truth.offset
    assert "c_1 XOR c_2 is symmetric" in out
    # The note is conditional: most rows of the table are noise.
    assert "If a phrase sits in one of the two messages" in out
    assert "Each phrase sits" not in out
    assert top.revealed.decode() in out


def test_break_restart_recovers_most_bytes_and_reports_thin_columns(
    live: Settings,
    invoke: Invoke,
    log: Logger,
    messages_file: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: accuracy clears the bar; the output counts thin positions.
    _sent(live, invoke)
    capsys.readouterr()
    assert invoke(live, "break", "restart") == 0
    out = capsys.readouterr().out
    truth = _truth(messages_file)
    finding = read_finding("restart", live.findings_dir, log=log)
    assert isinstance(finding, ColumnFinding)
    right = sum(
        a == b
        for f, t in zip(finding.plaintexts, truth, strict=True)
        for a, b in zip(f, t, strict=True)
    )
    assert right / sum(map(len, truth)) >= MIN_COLUMN_ACCURACY
    thin = sum(
        1 for j in range(max(map(len, truth))) if sum(len(t) > j for t in truth) < 3
    )
    assert f"{thin} positions" in out and "20 messages" in out


def test_cribdrag_for_a_reader_phrase_writes_nothing_and_warns_when_short(
    live: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: five rows, no finding, and a short phrase is flagged unreliable.
    _sent(live, invoke)
    capsys.readouterr()
    assert invoke(live, "cribdrag", "--crib", " Elizabeth ") == 0
    long_out = capsys.readouterr().out
    assert "unreliably" not in long_out
    assert not live.findings_dir.exists() or not list(live.findings_dir.iterdir())
    assert invoke(live, "cribdrag", "--crib", " the ") == 0
    assert "unreliably" in capsys.readouterr().out


def test_cribdrag_refuses_a_non_ascii_phrase_in_one_line(
    live: Settings, invoke: Invoke, capsys: pytest.CaptureFixture[str]
) -> None:
    # Property: a phrase outside ASCII is a reader line, not a traceback.
    _sent(live, invoke)
    capsys.readouterr()
    assert invoke(live, "cribdrag", "--crib", "café au lait") == 1
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 1 and "ASCII" in out, out


def test_the_attacks_never_import_the_key_store() -> None:
    # Property: eve's code cannot reach keys, because it never imports them.
    app = Path(__file__).resolve().parents[1]
    files = [
        *(app / "attacks").glob("*.py"),
        *app.glob("commands/break*.py"),
        app / "commands" / "cribdrag.py",
    ]
    # Test support (tests and conftest files) may use the truth; Eve may not.
    sources = [
        f for f in files if not f.name.endswith("_test.py") and f.name != "conftest.py"
    ]
    assert sources
    assert all("app.keys" not in f.read_text() for f in sources)
    assert any(f.name == "break_disk.py" for f in sources)
