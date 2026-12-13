"""Checks for crib-dragging two messages that share one pad."""

from __future__ import annotations

import random
from pathlib import Path

import pytest

from app.attacks.cribdrag import best_placements, drag
from app.errors import AttackError
from app.keys.messages import crib_truth, read_source, select_messages
from app.stats.english import English
from app.tuning import CRIBS
from app.xor.core import xor_bytes

_FIRST = b"It is a truth universally acknowledged, that a single man in possession"
_SECOND = b"Elizabeth was surprised at how quickly the letters from her sister came."
_CRIB = b" a single man"


def _pad(length: int) -> bytes:
    """A fixed pad: the tests need repeatable bytes, not secret ones."""
    return random.Random(7).randbytes(length)


def _xor(data: bytes, pad: bytes) -> bytes:
    """Encrypts `data` with the start of `pad`."""
    return bytes(d ^ p for d, p in zip(data, pad, strict=False))


def test_drag_ranks_the_true_offset_first_and_reveals_the_other_message(
    english: English,
) -> None:
    # Property: at the true offset the revealed bytes are the other message's.
    pad = _pad(80)
    first, second = _xor(_FIRST, pad), _xor(_SECOND, pad)
    top = drag(first, second, _CRIB, english.ngrams)[0]
    assert top.offset == _FIRST.index(_CRIB)
    assert top.revealed == _SECOND[top.offset : top.offset + len(_CRIB)]


def test_drag_is_the_same_when_the_messages_are_swapped(english: English) -> None:
    # Property: c_1 XOR c_2 is symmetric, so eve cannot tell the messages apart.
    pad = _pad(80)
    first, second = _xor(_FIRST, pad), _xor(_SECOND, pad)
    assert drag(first, second, _CRIB, english.ngrams) == drag(
        second, first, _CRIB, english.ngrams
    )


def test_placements_are_best_first_with_ties_by_offset(english: English) -> None:
    # Property: scores never rise down the list; a tie keeps the lower offset.
    pad = _pad(80)
    placements = drag(_xor(_FIRST, pad), _xor(_SECOND, pad), _CRIB, english.ngrams)
    pairs = list(zip(placements, placements[1:], strict=False))
    assert all(a.score >= b.score for a, b in pairs)
    assert all(a.offset < b.offset for a, b in pairs if a.score == b.score)


@pytest.mark.parametrize("seed", range(1, 6))
def test_the_true_crib_is_found_on_seeds_one_to_five(
    seed: int, english: English, messages_file: Path
) -> None:
    # Property: the top placement of the true crib has the true offset and
    # reveals the message that does not hold it.
    source = read_source(messages_file)
    pair = select_messages(source, seed=seed, session="restart")[:2]
    truth = crib_truth(*pair)
    assert truth is not None
    pad = _pad(max(map(len, pair)))
    first, second = (_xor(m, pad) for m in pair)
    placements = best_placements(first, second, CRIBS, english.ngrams)
    top = next(p for p in placements if p.crib == truth.crib)
    other = pair[1 - truth.holder]
    assert top.offset == truth.offset
    assert top.revealed == other[truth.offset : truth.offset + len(truth.crib)]


def test_best_placements_are_one_per_crib_best_first(english: English) -> None:
    # Property: every crib appears once and the scores fall down the list.
    pad = _pad(80)
    cribs = (_CRIB, b" universally")
    placements = best_placements(
        _xor(_FIRST, pad), _xor(_SECOND, pad), cribs, english.ngrams
    )
    assert sorted(p.crib for p in placements) == sorted(cribs)
    assert placements[0].score >= placements[1].score


def test_bad_cribs_are_refused_naming_the_lengths(english: English) -> None:
    # Property: empty, too long and non-ASCII cribs raise AttackError.
    first, second = b"a" * 20, b"b" * 30
    with pytest.raises(AttackError, match="empty"):
        drag(first, second, b"", english.ngrams)
    with pytest.raises(AttackError, match="21 bytes.*20"):
        drag(first, second, b"c" * 21, english.ngrams)
    with pytest.raises(AttackError, match="ASCII"):
        drag(first, second, "café au".encode(), english.ngrams)
    with pytest.raises(AttackError, match="at least 3"):
        drag(first, second, b"ab", english.ngrams)


def test_dragging_go_worked_example() -> None:
    # Property: MATHS.md section 8, m_2[i, i+l) = (c_1 XOR c_2)[i, i+l) XOR w
    # for w = "go" over the we go / no it pair, offsets 0 to 3.
    x = bytes.fromhex("190a000e1b")
    revealed = [xor_bytes(x[i : i + 2], b"go") for i in range(4)]
    assert revealed == [b"~e", b"mo", b"ga", b"it"]
