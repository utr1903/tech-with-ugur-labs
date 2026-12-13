"""Before step 1 of the lecture, `make keys`: draw every pad and the short key.

This is the only module in the lab that touches the operating system's
random source. Each use has its own pad: the wire of step 1, the disk
image of step 1, the wire of step 3 and the snapshots of step 4. Reusing
one pad for two uses is exactly the mistake the later steps break.
"""

from __future__ import annotations

import secrets
from collections.abc import Callable

from app.keys.scenario import Scenario
from app.tuning import DISK_PAD_BYTES, MESSAGE_LONGEST, STRICT_PAD_BYTES
from app.xor.periodicity import smallest_period

PAD_NAMES = ("otp-wire", "otp-disk", "restart-wire", "snapshot-disk", "repeat-disk")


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
    key = entropy(scenario.repeat_length)
    while smallest_period(key) != scenario.repeat_length:
        key = entropy(scenario.repeat_length)
    pads["repeat-disk"] = key
    return {name: pads[name] for name in PAD_NAMES}
