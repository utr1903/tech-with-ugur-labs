"""Checks for `app proof`, the exact-counting step of the lecture."""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

import pytest

from app.commands import proof
from app.commands.invoke import Invoke
from app.secrecy.counting import (
    EVEN_KEYS,
    UNIFORM_KEYS,
    SecrecyResult,
    boosted,
    check_perfect_secrecy,
    prior_from_counts,
    ruled_out,
)
from app.settings import Settings
from app.stats.english import English


def test_proof_prints_the_computed_counts(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    english: English,
) -> None:
    # Property: the printed numbers are the ones the counting functions compute.
    prior = prior_from_counts(english.bytes_model.counts)
    short = check_perfect_secrecy(prior, EVEN_KEYS)
    unseen = sum(1 for p in prior if p == 0)
    assert invoke(settings, "proof") == 0
    out = capsys.readouterr().out
    assert "256 keys" in out and "128 keys" in out
    assert f"{short.equal}" in out and f"256 x {unseen} = {256 * unseen}" in out
    assert "probability 1/256" in out
    assert "256 of 65536" in out
    # The counts leave no equal pair outside the unseen bytes, and say so.
    assert "from elsewhere" not in out
    assert "all of them have a message that never occurs" in out


def test_proof_prints_both_witness_pairs(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    english: English,
) -> None:
    # Property: one ruled-out pair (posterior 0) and one boosted pair are shown.
    prior = prior_from_counts(english.bytes_model.counts)
    witness = check_perfect_secrecy(prior, EVEN_KEYS).witness
    assert witness is not None
    c = witness[1]
    gone = ruled_out(prior, EVEN_KEYS, c)
    risen = boosted(prior, EVEN_KEYS, c)
    invoke(settings, "proof")
    out = capsys.readouterr().out
    seen = sum(1 for p in prior if p > 0)
    assert (
        f"Of the {seen} byte values that occur in the text, {len(gone)} are now "
        f"ruled out, and {len(risen)} gain probability." in out
    )
    assert f"Message {gone[0]:#04x}, ciphertext {c:#04x}" in out
    assert f"Message {risen[0]:#04x}, ciphertext {c:#04x}" in out
    assert "posterior   0 (= 0.00000000)" in out


def test_full_key_counts_match_the_table(
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
    english: English,
) -> None:
    # Property: under 256 keys the table reports every pair equal.
    prior = prior_from_counts(english.bytes_model.counts)
    full = check_perfect_secrecy(prior, UNIFORM_KEYS)
    invoke(settings, "proof")
    row = next(ln for ln in capsys.readouterr().out.splitlines() if "all 8 bits" in ln)
    assert row.split()[-2:] == [str(full.pairs), str(full.equal)]


def test_proof_output_is_deterministic(
    capsys: pytest.CaptureFixture[str], settings: Settings, invoke: Invoke
) -> None:
    # Property: no timings or randomness, so two runs print the same text.
    invoke(settings, "proof")
    first = capsys.readouterr().out
    invoke(settings, "proof")
    assert capsys.readouterr().out == first


def _skewed(monkeypatch: pytest.MonkeyPatch, keys: Sequence[int], shift: int) -> None:
    """Makes the proof see `shift` more equal pairs for one key space."""
    real = check_perfect_secrecy

    def fake(prior: Sequence[Fraction], space: Sequence[int]) -> SecrecyResult:
        """Returns the real count, moved by `shift` for the chosen keys."""
        result = real(prior, space)
        if tuple(space) != tuple(keys):
            return result
        return SecrecyResult(result.pairs, result.equal + shift, result.witness)

    monkeypatch.setattr(proof, "check_perfect_secrecy", fake)


def test_unchanged_claim_follows_the_count(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
) -> None:
    # Property: "every pair is unchanged" is printed only if every pair counted equal.
    invoke(settings, "proof")
    assert "every pair is unchanged" in capsys.readouterr().out
    _skewed(monkeypatch, UNIFORM_KEYS, -1)
    invoke(settings, "proof")
    out = capsys.readouterr().out
    assert "every pair is unchanged" not in out
    assert "65535 of 65536 pairs stay equal" in out


def test_equal_pairs_of_seen_bytes_are_reported(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    settings: Settings,
    invoke: Invoke,
) -> None:
    # Property: equal pairs beyond the unseen bytes are counted, not hidden.
    _skewed(monkeypatch, EVEN_KEYS, 5)
    invoke(settings, "proof")
    out = capsys.readouterr().out
    assert "and 5 have a message that does occur" in out
    assert "all of them" not in out
