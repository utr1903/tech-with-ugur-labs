"""Checks for the "it works" checks: the true key opens what was captured."""

from __future__ import annotations

import pytest

from app.ciphers import shift, substitution, vigenere
from app.ciphers.alphabet import LETTERS, to_letters, to_symbols
from app.keys.generate import generate_keys
from app.keys.store import Sent
from app.vault.sectors import seal
from app.verify.works import check_works_network, check_works_vault, decrypt_message

_PLAIN = "ATTACKATDAWN"


def _cipher_text(cipher: str) -> tuple[Sent, str]:
    """A sent record and the ciphertext of `_PLAIN` under its key."""
    keys = generate_keys(4)
    m = to_symbols(_PLAIN)
    if cipher == "caesar":
        return Sent(cipher, (_PLAIN,), (keys.shift,)), to_letters(
            shift.encrypt(m, keys.shift, LETTERS)
        )
    if cipher == "substitution":
        return Sent(cipher, (_PLAIN,), keys.substitution), to_letters(
            substitution.encrypt(m, keys.substitution)
        )
    return Sent(cipher, (_PLAIN,), keys.vigenere), to_letters(
        vigenere.encrypt(m, keys.vigenere, LETTERS)
    )


@pytest.mark.parametrize("cipher", ["caesar", "substitution", "vigenere"])
def test_decrypt_message_inverts_the_senders_encryption(cipher: str) -> None:
    # Property: the true key turns the captured ciphertext back into the message.
    sent, ciphertext = _cipher_text(cipher)
    assert decrypt_message(cipher, sent.key, ciphertext) == _PLAIN


def test_decrypt_message_treats_the_control_as_a_vigenere_pad() -> None:
    # Property: a one-time key as long as the message decrypts like Vigenere.
    key = tuple(range(len(_PLAIN)))
    cipher_text = to_letters(vigenere.encrypt(to_symbols(_PLAIN), key, LETTERS))
    assert decrypt_message("control", key, cipher_text) == _PLAIN


@pytest.mark.parametrize("cipher", ["caesar", "substitution", "vigenere"])
def test_works_network_passes_on_the_captured_traffic(cipher: str) -> None:
    # Property: decrypting what crossed the wire with the true key gives the sent text.
    sent, ciphertext = _cipher_text(cipher)
    result = check_works_network(sent, (ciphertext,))
    assert result.passed
    assert result.name == f"works-network-{cipher}"


def test_works_network_fails_when_the_capture_was_altered() -> None:
    # Property: a capture that differs from what was sent is a failure.
    sent, ciphertext = _cipher_text("caesar")
    assert not check_works_network(sent, ("B" + ciphertext[1:],)).passed


def test_works_network_fails_when_a_message_is_missing() -> None:
    # Property: fewer captured messages than sent ones is a failure, not a pass.
    keys = generate_keys(4)
    sent = Sent("caesar", (_PLAIN, _PLAIN), (keys.shift,))
    one = to_letters(shift.encrypt(to_symbols(_PLAIN), keys.shift, LETTERS))
    result = check_works_network(sent, (one,))
    assert not result.passed
    assert "1 of 2" in result.detail


def test_works_vault_passes_when_the_true_key_opens_the_image() -> None:
    # Property: unsealing with the true key gives exactly the packed folder.
    keys = generate_keys(4)
    archive = bytes(range(256)) * 4
    image = seal(archive, cipher="shift", key=(keys.disk_shift,))
    result = check_works_vault("shift", image, (keys.disk_shift,), archive)
    assert result.passed
    assert result.name == "works-vault-shift"


def test_works_vault_fails_with_a_different_archive() -> None:
    # Property: an image that does not hold the folder is reported as such.
    keys = generate_keys(4)
    archive = bytes(range(256)) * 4
    image = seal(archive, cipher="vigenere", key=keys.disk_vigenere)
    assert not check_works_vault(
        "vigenere", image, keys.disk_vigenere, b"x" * 1024
    ).passed


def test_works_network_fails_on_an_empty_session_or_capture() -> None:
    # Property: nothing sent, or nothing captured, proves nothing and fails.
    sent, ciphertext = _cipher_text("caesar")
    assert not check_works_network(Sent("caesar", (), sent.key), ()).passed
    assert not check_works_network(sent, ()).passed
    assert not check_works_network(Sent("caesar", ("",), sent.key), ("",)).passed
