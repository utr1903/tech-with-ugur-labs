"""Checks for the theory checks and the index-of-coincidence experiment."""

from __future__ import annotations

import dataclasses
import random

from app.attacks.findings import Finding
from app.ciphers import shift, substitution, vigenere
from app.ciphers.alphabet import LETTERS, to_letters
from app.ciphers.periodicity import smallest_period
from app.keys.generate import generate_keys
from app.keys.store import Sent
from app.stats.coincidence import index_of_coincidence
from app.stats.english import English
from app.tuning import IC_EXPERIMENT_TOLERANCE
from app.verify.theory import (
    KEYS_PER_PERIOD,
    PERIODS,
    IndexPoint,
    check_theory,
    draw_key,
    index_experiment,
)


def _plaintext(messages: tuple[tuple[int, ...], ...]) -> tuple[int, ...]:
    """The session's messages as one stream of symbols."""
    return tuple(s for m in messages for s in m)


def _session(
    messages: tuple[tuple[int, ...], ...],
) -> tuple[dict[str, Sent], dict[str, tuple[str, ...]], dict[str, Finding]]:
    """A consistent session for three ciphers: sent, captured and found."""
    keys = generate_keys(3)
    texts = tuple(to_letters(m) for m in messages)
    sents = {
        "caesar": Sent("caesar", texts, (keys.shift,)),
        "substitution": Sent("substitution", texts, keys.substitution),
        "vigenere": Sent("vigenere", texts, keys.vigenere),
    }
    captures = {
        "caesar": tuple(
            to_letters(shift.encrypt(m, keys.shift, LETTERS)) for m in messages
        ),
        "substitution": tuple(
            to_letters(substitution.encrypt(m, keys.substitution)) for m in messages
        ),
        "vigenere": tuple(
            to_letters(vigenere.encrypt(m, keys.vigenere, LETTERS)) for m in messages
        ),
    }
    findings = {c: Finding(c, s.key, texts, True) for c, s in sents.items()}
    return sents, captures, findings


def _points(messages: tuple[tuple[int, ...], ...]) -> tuple[IndexPoint, ...]:
    """The experiment's points for the test session, with a fixed rng."""
    return index_experiment(_plaintext(messages), rng=random.Random("3:index"))


def test_index_experiment_within_tolerance(
    messages: tuple[tuple[int, ...], ...],
) -> None:
    # Property: measured index follows the formula for periods 1, 2, 4, 8, 16.
    points = _points(messages)
    assert tuple(p.period for p in points) == PERIODS == (1, 2, 4, 8, 16)
    for point in points:
        assert abs(point.measured - point.expected) <= IC_EXPERIMENT_TOLERANCE


def test_index_experiment_falls_as_the_period_grows(
    messages: tuple[tuple[int, ...], ...],
) -> None:
    # Property: a longer key flattens the text, so the index falls towards 1/26.
    points = _points(messages)
    assert points[0].measured > points[-1].measured
    assert points[0].measured > 0.06


def test_index_experiment_is_repeatable(
    messages: tuple[tuple[int, ...], ...],
) -> None:
    # Property: the same rng seed gives the same keys and the same points.
    assert _points(messages) == _points(messages)


def test_drawn_keys_have_exactly_the_requested_period() -> None:
    # Property: a key that repeats a shorter one would measure the wrong period.
    rng = random.Random(1)
    for period in PERIODS:
        for _ in range(50):
            key = draw_key(period, rng)
            assert len(key) == period
            assert smallest_period(bytes(key)) == period


def test_theory_passes_on_a_consistent_session(
    english: English, messages: tuple[tuple[int, ...], ...]
) -> None:
    # Property: every theory check passes when the lab behaves as the lecture says.
    sents, captures, findings = _session(messages)
    checks = check_theory(english, sents, captures, findings, _points(messages))
    assert checks
    assert all(c.passed for c in checks), [c for c in checks if not c.passed]


def test_theory_fails_when_the_corpus_is_not_english(
    english: English, messages: tuple[tuple[int, ...], ...]
) -> None:
    # Property: a corpus whose index is far from English's fails the first check.
    sents, captures, findings = _session(messages)
    odd = dataclasses.replace(english, index=0.04)
    checks = check_theory(odd, sents, captures, findings, _points(messages))
    assert not checks[0].passed


def test_theory_fails_when_ciphertext_index_differs_from_plaintext(
    english: English, messages: tuple[tuple[int, ...], ...]
) -> None:
    # Property: relabelling keeps the index exactly; any change breaks it.
    sents, captures, findings = _session(messages)
    first = captures["caesar"][0]
    captures["caesar"] = ("A" * len(first), *captures["caesar"][1:])
    checks = check_theory(english, sents, captures, findings, _points(messages))
    verdicts = {c.name: c.passed for c in checks}
    assert not verdicts["theory-caesar-index"]
    assert verdicts["theory-substitution-index"]


def test_theory_fails_when_the_key_length_is_wrong(
    english: English, messages: tuple[tuple[int, ...], ...]
) -> None:
    # Property: an estimated Vigenere key length different from the real one fails.
    sents, captures, findings = _session(messages)
    wrong = dataclasses.replace(findings["vigenere"], key=sents["vigenere"].key[:-1])
    findings["vigenere"] = wrong
    checks = check_theory(english, sents, captures, findings, _points(messages))
    assert not {c.name: c.passed for c in checks}["theory-vigenere-key-length"]


def test_theory_fails_on_an_experiment_point_out_of_tolerance(
    english: English, messages: tuple[tuple[int, ...], ...]
) -> None:
    # Property: a measured index that strays from the formula is named and fails.
    sents, captures, findings = _session(messages)
    points = list(_points(messages))
    points[2] = dataclasses.replace(points[2], measured=points[2].measured + 0.05)
    checks = check_theory(english, sents, captures, findings, points)
    verdicts = {c.name: c.passed for c in checks}
    assert not verdicts["theory-index-period-4"]
    assert verdicts["theory-index-period-2"]


def test_theory_names_the_step_when_a_session_is_missing(
    english: English, messages: tuple[tuple[int, ...], ...]
) -> None:
    # Property: a missing session is a FAIL naming the step, not a crash.
    sents, captures, findings = _session(messages)
    del sents["caesar"], captures["caesar"]
    checks = check_theory(english, sents, captures, findings, _points(messages))
    missing = next(c for c in checks if c.name == "theory-caesar-index")
    assert not missing.passed
    assert "make caesar" in missing.detail


def test_theory_without_points_names_the_vigenere_step(
    english: English, messages: tuple[tuple[int, ...], ...]
) -> None:
    # Property: with no experiment points the check fails and says why.
    sents, captures, findings = _session(messages)
    checks = check_theory(english, sents, captures, findings, ())
    missing = next(c for c in checks if c.name == "theory-index-experiment")
    assert not missing.passed
    assert "make vigenere" in missing.detail


def test_each_point_is_the_mean_over_independent_keys(
    messages: tuple[tuple[int, ...], ...],
) -> None:
    # Property: a point is the mean index over KEYS_PER_PERIOD keys from one rng.
    plain = _plaintext(messages)
    rng = random.Random("replay")
    expected = [
        index_of_coincidence(
            vigenere.encrypt(plain, draw_key(1, rng), LETTERS), LETTERS
        )
        for _ in range(KEYS_PER_PERIOD)
    ]
    first = index_experiment(plain, rng=random.Random("replay"))[0]
    assert KEYS_PER_PERIOD == 32
    assert first.measured == sum(expected) / KEYS_PER_PERIOD


def test_theory_fails_when_the_session_or_capture_is_empty(
    english: English, messages: tuple[tuple[int, ...], ...]
) -> None:
    # Property: an index of nothing equals an index of nothing, which is no evidence.
    sents, captures, findings = _session(messages)
    captures["caesar"] = ()
    sents["substitution"] = Sent("substitution", (), sents["substitution"].key)
    checks = check_theory(english, sents, captures, findings, _points(messages))
    verdicts = {c.name: c.passed for c in checks}
    assert not verdicts["theory-caesar-index"]
    assert not verdicts["theory-substitution-index"]
