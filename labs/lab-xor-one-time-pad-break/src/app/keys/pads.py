"""Before step 1 of the lecture, `make keys`: draw every pad and the short key.

This is the only module in the lab that touches the operating system's
random source. Each use has its own pad: the wire of step 1, the disk
image of step 1, the wire of step 3 and the snapshots of step 4. Reusing
one pad for two uses is exactly the mistake the later steps break.
"""

from __future__ import annotations

import secrets
from collections.abc import Callable

from app.errors import KeyStoreError
from app.keys.scenario import Scenario
from app.tuning import DISK_PAD_BYTES, MESSAGE_LONGEST, STRICT_PAD_BYTES
from app.xor.periodicity import smallest_period

PAD_NAMES = ("otp-wire", "otp-disk", "restart-wire", "snapshot-disk", "repeat-disk")

# Draws allowed for the short key. A random key has a shorter period
# with odds of about 1 in 255 (mostly when its last byte equals its
# first), so 100 failures in a row (about 1 in 2^800) mean the source is
# broken, not unlucky.
_MAX_KEY_DRAWS = 100


def draw_pads(
    scenario: Scenario, *, entropy: Callable[[int], bytes] = secrets.token_bytes
) -> dict[str, bytes]:
    """Draws the five pads; `entropy(n)` must return n random bytes."""
    # Every pad is fresh and independent: one call per pad, sized by use.
    pads = {
        "otp-wire": entropy(STRICT_PAD_BYTES),
        "otp-disk": entropy(DISK_PAD_BYTES),
        "restart-wire": entropy(MESSAGE_LONGEST),
        "snapshot-disk": entropy(DISK_PAD_BYTES),
    }
    # The short key must not repeat inside itself: a key of length L
    # whose smallest period is p < L is really a key of length p, and
    # the lecture would then name the wrong L. Redraw until period == L.
    pads["repeat-disk"] = _draw_short_key(scenario.repeat_length, entropy)
    return {name: pads[name] for name in PAD_NAMES}


def _draw_short_key(length: int, entropy: Callable[[int], bytes]) -> bytes:
    """Draws a key of `length` bytes whose smallest period is `length`."""
    # Bounded, so a broken random source ends in an error, not a hang.
    for _ in range(_MAX_KEY_DRAWS):
        key = entropy(length)
        if smallest_period(key) == length:
            return key
    raise KeyStoreError(
        f"the random source gave {_MAX_KEY_DRAWS} short keys in a row that "
        "repeat inside themselves; it cannot be trusted"
    )
