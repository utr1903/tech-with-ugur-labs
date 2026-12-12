"""`make verify`, the "it works" group: the true key opens what went out.

Eve's findings are one half of the verdict. The other half shows the
system itself is sound: decrypting the capture (what crossed the wire)
and the sealed images (what sits on the disk) with the true keys must
give back exactly what was sent and sealed.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.ciphers import shift, substitution, vigenere
from app.ciphers.alphabet import LETTERS, to_letters, to_symbols
from app.keys.store import Sent
from app.verify.checks import Check, unseals_to


def decrypt_message(cipher: str, key: Sequence[int], text: str) -> str:
    """Decrypts one captured message under the true key of `cipher`."""
    c = to_symbols(text)
    if cipher == "caesar":
        # m_i = (c_i - k) mod 26
        return to_letters(shift.decrypt(c, key[0], LETTERS))
    if cipher == "substitution":
        # m_i = pi^{-1}(c_i)
        return to_letters(substitution.decrypt(c, key))
    # m_i = (c_i - k_{i mod L}) mod 26; the one-time pad is the same
    # cipher with a key as long as the message.
    return to_letters(vigenere.decrypt(c, key, LETTERS))


def check_works_network(sent: Sent, captured: Sequence[str]) -> Check:
    """Checks that decrypting the capture with the true key gives the messages."""
    name = f"works-network-{sent.cipher}"
    # Each message restarts its key at position 0, so each is decrypted alone.
    opened = tuple(decrypt_message(sent.cipher, sent.key, c) for c in captured)
    right = sum(o == m for o, m in zip(opened, sent.messages, strict=False))
    # Every sent message must come back, and nothing extra may have
    # crossed; an empty session proves nothing, so it cannot pass.
    passed = 0 < right == len(sent.messages) == len(captured) and any(captured)
    return Check(
        name,
        passed,
        f"{right} of {len(sent.messages)} captured messages decrypt to what was sent",
    )


def check_works_vault(
    cipher: str, image: bytes, key: Sequence[int], archive: bytes
) -> Check:
    """Checks that the true key unseals the image into the packed folder."""
    opens = unseals_to(image, f"disk-{cipher}", tuple(key), archive)
    return Check(
        f"works-vault-{cipher}",
        opens,
        "the true key unseals the image into the sample folder"
        if opens
        else "the true key does not unseal the image into the sample folder",
    )
