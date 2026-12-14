"""Steps 4 and 6 of the lecture: image files, and fingerprints of the folder.

The vault writes the sealed images; Eve reads them back and the reader
checks that opening them gives the original files, byte for byte.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from app.errors import VaultError
from app.logging_setup import Logger

# One image per generator, named for the keystream it is sealed under.
IMAGE_NAMES = {
    "lcg": "disk-lcg.img",
    "lfsr": "disk-lfsr.img",
    "control": "disk-control.img",
}

# The key each image is sealed under; "lcg-disk" is the secret-modulus LCG,
# the LCG whose modulus is secret.
IMAGE_KEYS = {
    "lcg": "lcg-disk",
    "lfsr": "lfsr-disk",
    "control": "control-disk",
}

# The `make` step that writes each image, for the message of a missing one.
_STEPS = {
    "lcg": "disk",
    "lfsr": "disk",
    "control": "control",
}


def write_image(directory: Path, name: str, image: bytes, *, log: Logger) -> Path:
    """Writes the sealed `image` called `name` into `directory`."""
    path = directory / IMAGE_NAMES[name]
    try:
        log.info("Writing disk image...", path=str(path), bytes=len(image))
        directory.mkdir(parents=True, exist_ok=True)
        path.write_bytes(image)
    except OSError as err:
        log.exception("Writing disk image failed.", path=str(path))
        raise VaultError(
            f"cannot write {path.name} in {directory}: {err.strerror}"
        ) from err
    except Exception:
        log.exception("Writing disk image failed.", path=str(path))
        raise
    else:
        log.info("Writing disk image succeeded.", path=str(path))
        return path


def read_image(directory: Path, name: str, *, log: Logger) -> bytes:
    """Reads the sealed image called `name`, naming the step if it is absent."""
    path = directory / IMAGE_NAMES[name]
    step = _STEPS[name]
    # A missing image means the seal step has not run yet.
    if not path.is_file():
        raise VaultError(f"{path.name} not found, run `make {step}` first")
    try:
        log.info("Reading disk image...", path=str(path))
        image = path.read_bytes()
    except OSError as err:
        log.exception("Reading disk image failed.", path=str(path))
        raise VaultError(
            f"cannot read {path.name}: {err.strerror}; run `make {step}` again"
        ) from err
    except Exception:
        log.exception("Reading disk image failed.", path=str(path))
        raise
    else:
        log.info("Reading disk image succeeded.", bytes=len(image))
        return image


def file_digests(folder: Path) -> dict[str, str]:
    """Returns the SHA-256 of every regular file under `folder`, by name."""
    # Names are relative and sorted so two folders compare equal exactly
    # when they hold the same files with the same bytes.
    files = sorted(p for p in folder.rglob("*") if p.is_file() and not p.is_symlink())
    return {
        p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in files
    }
