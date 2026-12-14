"""Checks for encrypting a session under a keystream and decrypting a frame."""

from __future__ import annotations

import random

import pytest

from app.errors import KeystreamExhaustedError
from app.keys.draw import draw_keys
from app.keys.scenario import draw_scenario
from app.keystream.generator import GeneratorKey
from app.net.capture import Captured
from app.net.encrypt import decrypt_frame, encrypt_session

_KEYS = draw_keys(draw_scenario(1), random.Random("encrypt-test").randbytes)
_MESSAGES = (b"first message", b"second, a little longer", b"third")


def _key(name: str) -> GeneratorKey:
    """Returns the drawn key of the wire session `name`."""
    return _KEYS[f"{name}-wire"]


@pytest.mark.parametrize("name", ["lcg", "lcg-secret", "lfsr", "control"])
def test_offsets_are_consecutive_and_start_at_used(name: str) -> None:
    # Property: message i starts where message i - 1 ended, the first at `used`.
    out = encrypt_session(_key(name), 37, _MESSAGES)
    ends = [f.offset + len(f.ciphertext) for f in out.frames]
    assert [f.offset for f in out.frames] == [37, *ends[:-1]]
    assert out.used == ends[-1] == 37 + sum(map(len, _MESSAGES))


@pytest.mark.parametrize("name", ["lcg", "lcg-secret", "lfsr", "control"])
def test_decrypt_frame_returns_every_message(name: str) -> None:
    # Property: decrypting a frame with the same key gives the message back.
    out = encrypt_session(_key(name), 5, _MESSAGES)
    plain = tuple(decrypt_frame(_key(name), f) for f in out.frames)
    assert plain == _MESSAGES


def test_ciphertext_differs_from_plaintext() -> None:
    # Property: the keystream really is XORed in, so no frame equals its message.
    out = encrypt_session(_key("lfsr"), 0, _MESSAGES)
    assert all(f.ciphertext != m for f, m in zip(out.frames, _MESSAGES, strict=True))


def test_no_messages_leave_the_offset_where_it_was() -> None:
    # Property: nothing to send spends nothing.
    assert encrypt_session(_key("lcg"), 12, ()).used == 12


def test_decrypting_at_the_wrong_offset_gives_noise() -> None:
    # Property: the offset in the frame matters; a shifted one does not decrypt.
    frame = encrypt_session(_key("lcg"), 0, _MESSAGES).frames[0]
    shifted = Captured(frame.offset + 1, frame.ciphertext)
    assert decrypt_frame(_key("lcg"), shifted) != _MESSAGES[0]


def test_secret_modulus_key_refuses_to_pass_its_checked_keystream() -> None:
    # Property: past bound_words * 4 bytes a secret-modulus key sends nothing.
    key = _key("lcg-secret")
    with pytest.raises(KeystreamExhaustedError, match="make keys"):
        encrypt_session(key, 0, _MESSAGES, bound_words=10)


def test_secret_modulus_key_may_use_exactly_its_checked_keystream() -> None:
    # Property: the bound is inclusive; 10 words are 40 bytes and 40 bytes fit.
    out = encrypt_session(_key("lcg-secret"), 0, (b"x" * 40,), bound_words=10)
    assert out.used == 40


def test_the_bound_counts_from_the_used_offset() -> None:
    # Property: a rerun is refused when its start plus its length passes the bound.
    with pytest.raises(KeystreamExhaustedError):
        encrypt_session(_key("lcg-secret"), 30, (b"x" * 11,), bound_words=10)


@pytest.mark.parametrize("name", ["lcg", "lfsr", "control"])
def test_other_generators_have_no_such_bound(name: str) -> None:
    # Property: the public modulus, the LFSR and the control are not refused.
    out = encrypt_session(_key(name), 0, _MESSAGES, bound_words=1)
    assert out.used == sum(map(len, _MESSAGES))
