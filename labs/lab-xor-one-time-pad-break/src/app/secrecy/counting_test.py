"""Checks for perfect secrecy by exact counting over one-byte messages."""

from __future__ import annotations

from fractions import Fraction

import pytest

from app.errors import AttackError
from app.secrecy.counting import (
    EVEN_KEYS,
    UNIFORM_KEYS,
    boosted,
    check_perfect_secrecy,
    cipher_probability,
    posterior,
    prior_from_counts,
    ruled_out,
    two_byte_consistent,
)
from app.stats.english import English

# A prior that is positive on every byte value and far from uniform.
SKEWED = prior_from_counts(tuple(range(1, 257)))


def test_key_spaces_have_the_right_size() -> None:
    # Property: 256 keys, and 128 keys with the lowest bit fixed to 0.
    assert tuple(range(256)) == UNIFORM_KEYS
    assert tuple(range(0, 256, 2)) == EVEN_KEYS


def test_prior_is_exact_and_sums_to_one() -> None:
    # Property: Pr[M = m] = count_m / total, as exact fractions summing to 1.
    prior = prior_from_counts(tuple([1, 3] + [0] * 254))
    assert prior[1] == Fraction(3, 4)
    assert sum(prior) == 1


def test_prior_needs_256_counts_and_some_text() -> None:
    # Property: a wrong-sized or all-zero count table is refused.
    with pytest.raises(AttackError):
        prior_from_counts((1, 2))
    with pytest.raises(AttackError):
        prior_from_counts((0,) * 256)


def test_uniform_key_gives_perfect_secrecy() -> None:
    # Property: Pr[M = m | C = c] = Pr[M = m] for all 65,536 pairs.
    result = check_perfect_secrecy(SKEWED, UNIFORM_KEYS)
    assert (result.pairs, result.equal, result.witness) == (65536, 65536, None)


def test_even_keys_break_the_equality() -> None:
    # Property: with 128 keys no pair keeps its prior, and the witness shows it.
    result = check_perfect_secrecy(SKEWED, EVEN_KEYS)
    assert (result.pairs, result.equal) == (65536, 0)
    assert result.witness == (0, 0)
    m, c = result.witness
    # Pr[C = c] = sum over keys of Pr[M = c XOR k] / |K|, recomputed here.
    p_c = sum(SKEWED[c ^ k] for k in EVEN_KEYS) / len(EVEN_KEYS)
    posterior = SKEWED[m] * Fraction(1, len(EVEN_KEYS)) / p_c
    assert posterior != SKEWED[m]


def test_corpus_prior_under_both_key_spaces(english: English) -> None:
    # Property: the corpus gives 65,536 equal pairs, and under 128 keys
    # only the bytes that never occur keep an equal pair (0 = 0).
    prior = prior_from_counts(english.bytes_model.counts)
    uniform = check_perfect_secrecy(prior, UNIFORM_KEYS)
    assert uniform.equal == uniform.pairs == 65536
    restricted = check_perfect_secrecy(prior, EVEN_KEYS)
    unseen = sum(1 for count in english.bytes_model.counts if count == 0)
    assert unseen > 0
    assert restricted.equal == 256 * unseen


@pytest.mark.parametrize("ciphertext", [(0, 0), (255, 1), (7, 200), (65, 65)])
def test_two_bytes_leave_256_messages_possible(ciphertext: tuple[int, int]) -> None:
    # Property: of 65,536 two-byte messages exactly 256 map to any ciphertext.
    assert two_byte_consistent(ciphertext) == 256


def test_uniform_key_makes_every_ciphertext_equally_likely() -> None:
    # Property: Pr[C = c] = 1/256 for every c under the uniform key.
    assert {cipher_probability(SKEWED, UNIFORM_KEYS, c) for c in range(256)} == {
        Fraction(1, 256)
    }


def test_posterior_matches_bayes_by_hand() -> None:
    # Property: Pr[M = m | C = c] = Pr[M = m] Pr[K = m XOR c] / Pr[C = c].
    prior = prior_from_counts(tuple([1, 3] + [0] * 254))
    # Keys {0, 1}: c = 1 comes from m = 1 (k = 0) or m = 0 (k = 1).
    assert posterior(prior, (0, 1), 1, 1) == Fraction(3, 4)
    assert posterior(prior, (0, 1), 0, 1) == Fraction(1, 4)
    assert posterior(prior, UNIFORM_KEYS, 1, 7) == prior[1]


def test_posterior_of_an_impossible_ciphertext_is_refused() -> None:
    # Property: with Pr[C = c] = 0 there is nothing to divide by.
    prior = prior_from_counts(tuple([1] + [0] * 255))
    with pytest.raises(AttackError):
        posterior(prior, (0,), 5, 5)


def test_ruled_out_and_boosted_split_the_messages() -> None:
    # Property: under even keys, m XOR c odd is ruled out, even is boosted.
    assert ruled_out(SKEWED, EVEN_KEYS, 0) == tuple(range(1, 256, 2))
    assert boosted(SKEWED, EVEN_KEYS, 0) == tuple(range(0, 256, 2))


def test_bad_inputs_are_refused() -> None:
    # Property: wrong-sized priors and empty or out-of-range keys are named failures.
    with pytest.raises(AttackError):
        check_perfect_secrecy(SKEWED[:10], UNIFORM_KEYS)
    with pytest.raises(AttackError):
        check_perfect_secrecy(SKEWED, ())
    with pytest.raises(AttackError):
        check_perfect_secrecy(SKEWED, (0, 256))
    with pytest.raises(AttackError):
        posterior(SKEWED, (-1,), 0, 0)
