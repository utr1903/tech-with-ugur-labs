"""Steps 1, 4 and 5 of the lecture: packing a folder into a tar archive and back.

The archive is the "disk image" of the lecture. Its format fixes the
bytes at both ends, which is what the disk attacks rely on. Step 4
also appends one file to an existing archive, writing it over the
zeros that end the archive so no earlier byte changes.
"""

from __future__ import annotations

import io
import tarfile
from pathlib import Path

from app.errors import VaultError
from app.logging_setup import Logger

# Owner-read/write, group and others read: the same for every file.
_MODE = 0o644


def _header(name: str, size: int) -> tarfile.TarInfo:
    """Builds a header that depends only on the file's name and size."""
    # Name, owner and time are fixed so the same folder always gives the
    # same bytes, whoever packs it and whenever.
    info = tarfile.TarInfo(name)
    info.size = size
    info.mode = _MODE
    info.mtime = 0
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    return info


def _entry(folder: Path, path: Path) -> tarfile.TarInfo:
    """Builds the header of one file of `folder`."""
    return _header(path.relative_to(folder).as_posix(), path.stat().st_size)


def pack_folder(folder: Path, *, log: Logger) -> bytes:
    """Packs every regular file under `folder` into a ustar archive."""
    # Without the folder there is nothing to pack.
    if not folder.is_dir():
        raise VaultError(f"{folder} is not a folder")
    try:
        log.info("Packing folder...", folder=str(folder))
        # Only regular files, in name order, so the archive is stable.
        files = sorted(
            (p for p in folder.rglob("*") if p.is_file() and not p.is_symlink()),
            key=lambda p: p.relative_to(folder).as_posix(),
        )
        buffer = io.BytesIO()
        # USTAR: a fixed, simple format with the magic at offset 257.
        # Closing the archive appends the two zero blocks, and tarfile
        # pads to its 10240-byte record, which this lab keeps.
        with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for path in files:
                with path.open("rb") as handle:
                    tar.addfile(_entry(folder, path), handle)
        data = buffer.getvalue()
    except Exception:
        log.exception("Packing folder failed.", folder=str(folder))
        raise
    else:
        log.info("Packing folder succeeded.", files=len(files), bytes=len(data))
        return data


def unpack_archive(data: bytes, destination: Path, *, log: Logger) -> None:
    """Extracts a tar archive held in memory into `destination`."""
    try:
        log.info("Unpacking archive...", bytes=len(data), destination=str(destination))
        # The "data" filter refuses absolute paths, links that escape and
        # special files, so a damaged or hostile archive cannot write
        # outside `destination`.
        with tarfile.open(fileobj=io.BytesIO(data), mode="r") as tar:
            tar.extractall(destination, filter="data")
    except tarfile.TarError as err:
        log.exception("Unpacking archive failed.", destination=str(destination))
        raise VaultError(f"the disk image is not a readable archive: {err}") from err
    except Exception:
        log.exception("Unpacking archive failed.", destination=str(destination))
        raise
    else:
        log.info("Unpacking archive succeeded.", destination=str(destination))


def zero_tail(archive: bytes) -> int:
    """Counts the zero bytes at the very end of `archive`."""
    # The end-of-archive blocks and the record padding are all zeros, so
    # this is the room an added file can be written into.
    return len(archive) - len(archive.rstrip(b"\0"))


def append_file(archive: bytes, name: str, content: bytes, *, log: Logger) -> bytes:
    """Adds one file to `archive` over its end zeros, leaving earlier bytes alone."""
    # A sector is the unit of the image, so the entry costs its 512-byte
    # header plus the content rounded up to whole 512-byte blocks.
    needed = 512 + -(-len(content) // 512) * 512
    room = zero_tail(archive)
    if needed > room:
        raise VaultError(
            f"{name} needs {needed} bytes but the archive ends in only "
            f"{room} zero bytes"
        )
    try:
        log.info("Appending file...", name=name, bytes=len(content), room=room)
        buffer = io.BytesIO(archive)
        # Append mode finds where the last entry ends, writes the new
        # entry there, then writes the two end blocks again.
        with tarfile.open(fileobj=buffer, mode="a", format=tarfile.USTAR_FORMAT) as tar:
            tar.addfile(_header(name, len(content)), io.BytesIO(content))
        data = buffer.getvalue()
    except Exception:
        log.exception("Appending file failed.", name=name)
        raise
    # The snapshots are sealed under one pad, so they must stay the same
    # size; an entry that pushed the end blocks past the end is refused.
    if len(data) != len(archive):
        raise VaultError(f"{name} does not fit before the end of the archive")
    log.info("Appending file succeeded.", bytes=len(data))
    return data
