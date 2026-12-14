"""Checks for loading what the verifier may read."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from app.errors import VerificationError
from app.keys.conftest import make_entropy
from app.keys.draw import draw_hash, draw_lcg_public, draw_lfsr
from app.keys.sent import Sent
from app.keys.store import save_key, save_sent, save_used
from app.logging_setup import Logger
from app.settings import Settings, load_settings
from app.vault.archive import pack_folder
from app.verify.truth import (
    finding_text,
    has_finding,
    load_control,
    load_disk,
    load_wire,
)


@pytest.fixture
def settings(tmp_path: Path, sample_folder: Path) -> Settings:
    """Settings whose key store and findings live under the test's folder."""
    return dataclasses.replace(
        load_settings(),
        keys_dir=tmp_path / "keys",
        findings_dir=tmp_path / "findings",
        sample_dir=sample_folder,
    )


def test_a_wire_session_is_its_key_used_offset_and_sent_record(
    settings: Settings, log: Logger
) -> None:
    # Property: the three pieces come back exactly as alice stored them.
    key = draw_lcg_public(make_entropy("truth"))
    sent = Sent("lcg", (b"one", b"two"), (5, 8))
    save_key("lcg-wire", key, settings.keys_dir, log=log)
    save_used("lcg-wire", 11, settings.keys_dir, log=log)
    save_sent(sent, settings.keys_dir, log=log)
    truth = load_wire("lcg", settings, log=log)
    assert (truth.key, truth.used, truth.sent) == (key, 11, sent)


def test_the_disk_truth_is_the_vaults_own_packing_of_the_folder(
    settings: Settings, log: Logger
) -> None:
    # Property: the archive is pack_folder's output; the names are sorted.
    entropy = make_entropy("disk-truth")
    save_key("lcg-disk", draw_lcg_public(entropy), settings.keys_dir, log=log)
    save_key("lfsr-disk", draw_lfsr(61, entropy), settings.keys_dir, log=log)
    truth = load_disk(settings, log=log)
    assert truth.archive == pack_folder(settings.sample_dir, log=log)
    assert truth.names == tuple(sorted(truth.names)) and truth.names


def test_a_control_key_of_another_family_is_refused(
    settings: Settings, log: Logger
) -> None:
    # Property: only hash-counter secrets are searched for; a stray key is a
    # plain error, not a silent pass.
    entropy = make_entropy("control-truth")
    save_key("control-wire", draw_hash(entropy), settings.keys_dir, log=log)
    save_key("control-disk", draw_lfsr(61, entropy), settings.keys_dir, log=log)
    with pytest.raises(VerificationError, match="control-disk"):
        load_control(settings, log=log)


def test_the_control_truth_is_both_keys_the_sent_offsets_and_the_archive_size(
    settings: Settings, log: Logger
) -> None:
    # Property: the held-out positions are tied to the sent record's offsets
    # and to the length of the archive the vault packs.
    entropy = make_entropy("control-count")
    wire, disk = draw_hash(entropy), draw_hash(entropy)
    save_key("control-wire", wire, settings.keys_dir, log=log)
    save_key("control-disk", disk, settings.keys_dir, log=log)
    save_sent(
        Sent("control", (b"a", b"b", b"c"), (0, 1, 2)), settings.keys_dir, log=log
    )
    truth = load_control(settings, log=log)
    assert (truth.wire, truth.disk, truth.offsets, truth.messages) == (
        wire,
        disk,
        (0, 1, 2),
        3,
    )
    assert truth.archive_bytes == len(pack_folder(settings.sample_dir, log=log))
    assert truth.secrets == (wire.secret, disk.secret)


def test_a_finding_is_present_only_once_its_file_exists(settings: Settings) -> None:
    # Property: no file means "not run"; its text is then not readable.
    assert not has_finding("lcg", settings)
    with pytest.raises(VerificationError, match="make break-lcg"):
        finding_text("lcg", settings)
    settings.findings_dir.mkdir()
    (settings.findings_dir / "lcg.json").write_text("{}\n", "utf-8")
    assert has_finding("lcg", settings)
    assert finding_text("lcg", settings) == "{}\n"
