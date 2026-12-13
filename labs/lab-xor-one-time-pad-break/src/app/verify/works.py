"""`make verify`, the "it works" group: the real pads open what went out.

Eve's findings are one half of the verdict. The other half shows the
system itself is sound: decrypting the capture of steps 1 and 3 and
unsealing the images of steps 1, 4 and 5 with the real pads and key
must give back exactly what was sent and sealed.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.errors import LabError
from app.keys.store import Refusal, Sent
from app.net.capture import Captured
from app.net.encrypt import decrypt_frame
from app.vault.sectors import apply_pad, apply_repeat
from app.verify.checks import Check


def _decrypts(pad: bytes, frame: Captured, message: bytes) -> bool:
    """Tells whether one frame decrypts to `message` under the real pad."""
    # m = c XOR pad[offset : offset + len(c)], with the offset the frame
    # carries, exactly as bob decrypts it; a frame reaching past the pad
    # decrypts to nothing.
    try:
        return decrypt_frame(pad, frame) == message
    except LabError:
        return False


def _opened(sent: Sent, frames: Sequence[Captured], pad: bytes) -> int:
    """Counts the frames that decrypt to the message sent in their place."""
    return sum(
        _decrypts(pad, f, m) for f, m in zip(frames, sent.messages, strict=False)
    )


def _offset_problems(sent: Sent, frames: Sequence[Captured]) -> list[str]:
    """Lists every way the strict offsets fail to be back to back from 0."""
    problems: list[str] = []
    if tuple(f.offset for f in frames) != sent.offsets:
        problems.append("captured offsets differ from the record")
    # offset_0 = 0 and offset_{i+1} = offset_i + len(m_i): consecutive,
    # so no two messages share a pad byte.
    expected = 0
    for i, (offset, m) in enumerate(zip(sent.offsets, sent.messages, strict=False)):
        if offset != expected:
            problems.append(
                f"message {i + 1} starts at offset {offset}, not {expected}"
            )
            break
        expected += len(m)
    return problems


def _refusal_problems(refusal: Refusal | None, left: int) -> list[str]:
    """Lists every way the refusal disagrees with the pad that ran out."""
    if refusal is None:
        return ["no refusal was recorded"]
    problems: list[str] = []
    # left = len(pad) - used: alice must report the bytes really left.
    if refusal.left != left:
        problems.append(
            f"refusal reports {refusal.left} bytes left, the pad has {left} left"
        )
    # A message that fit would have been sent, so it must need more than is left.
    if refusal.needed <= refusal.left:
        problems.append(
            f"refused {refusal.needed} bytes although {refusal.left} were left"
        )
    return problems


def check_otp_wire(
    sent: Sent, frames: Sequence[Captured], pad: bytes, used: int
) -> Check:
    """Checks step 1: bob's view, the offsets, the bytes spent, the refusal."""
    count = len(sent.messages)
    total = sum(map(len, sent.messages))
    right = _opened(sent, frames, pad)
    problems = _offset_problems(sent, frames)
    # Every sent message came back and nothing extra crossed; an empty
    # session proves nothing, so it cannot pass.
    if not 0 < right == count == len(frames):
        problems.append(f"{right} of {count} messages decrypt to what was sent")
    # The persisted offset must equal the bytes sent: none skipped, none reused.
    if used != total:
        problems.append(f"{used} pad bytes marked used for {total} bytes sent")
    refusal = sent.refusal
    problems += _refusal_problems(refusal, len(pad) - used)
    if problems or refusal is None:
        return Check("otp wire", False, "; ".join(problems))
    return Check(
        "otp wire",
        True,
        f"{count} messages decrypt to what was sent, offsets back to back, "
        f"{total} pad bytes used once, refused {refusal.needed} bytes "
        f"with {refusal.left} left",
    )


def check_restart_wire(sent: Sent, frames: Sequence[Captured], pad: bytes) -> Check:
    """Checks step 3: the capture decrypts to the record, every offset 0."""
    count = len(sent.messages)
    right = _opened(sent, frames, pad)
    # The mistake of step 3 is exactly this: every frame starts at offset 0.
    restarted = all(f.offset == 0 for f in frames) and all(o == 0 for o in sent.offsets)
    passed = 0 < right == count == len(frames) and restarted
    detail = f"{right} of {count} messages decrypt to what was sent, " + (
        "every offset 0" if restarted else "an offset is not 0"
    )
    return Check("restart wire", passed, detail)


def _unseals(image: bytes, key: bytes, archive: bytes, *, repeat: bool) -> bool:
    """Tells whether unsealing `image` with `key` gives exactly `archive`."""
    # XOR is its own inverse: m = c XOR k. A key the vault refuses (too
    # short, empty) opens nothing.
    try:
        opened = apply_repeat(image, key) if repeat else apply_pad(image, key)
    except LabError:
        return False
    return opened == archive


def check_disk(
    name: str, pairs: Sequence[tuple[bytes, bytes]], key: bytes, *, repeat: bool
) -> Check:
    """Checks that the real key unseals every (image, archive) pair."""
    opened = sum(_unseals(i, key, a, repeat=repeat) for i, a in pairs)
    # The short key's length L is public; its bytes never appear.
    what = f"key (L = {len(key)})" if repeat else "pad"
    return Check(
        name,
        0 < opened == len(pairs),
        f"the real {what} unseals {opened} of {len(pairs)} images into the "
        f"sample folder ({sum(len(a) for _, a in pairs)} bytes)",
    )
