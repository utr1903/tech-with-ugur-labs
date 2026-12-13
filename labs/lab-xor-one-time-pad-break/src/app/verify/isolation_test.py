"""Checks for the isolation audit of the rendered Compose configuration."""

from __future__ import annotations

import copy
from collections.abc import Callable

import pytest

from app.verify.checks import Check
from app.verify.compose_sample_test import (
    Config,
    bind,
    mount,
    real_config,
    service,
    volumes,
)
from app.verify.isolation import check_isolation


def _failed(checks: tuple[Check, ...]) -> set[str]:
    """The names of the checks that failed."""
    return {c.name for c in checks if not c.passed}


def _add_eve_volume(mount: dict[str, object]) -> Callable[[Config], None]:
    """A fault that gives Eve one more mount."""
    return lambda config: volumes(config, "eve").append(mount)


def _set_eve(field: str, value: object) -> Callable[[Config], None]:
    """A fault that sets one field of Eve's service."""
    return lambda config: service(config, "eve").__setitem__(field, value)


def _capture_writable(config: Config) -> None:
    """A fault that makes Eve's capture mount writable."""
    volumes(config, "eve")[0] = mount("capture", read_only=False)


def _alice_mounts_findings(config: Config) -> None:
    """A fault that lets alice mount the findings."""
    volumes(config, "alice").append(mount("findings", read_only=False))


def _verifier_writes_findings(config: Config) -> None:
    """A fault that makes the verifier's findings mount writable."""
    volumes(config, "verifier")[3] = mount("findings", read_only=False)


def _wire_mounts_keys(config: Config) -> None:
    """A fault that gives the wire the keys."""
    volumes(config, "wire").append(mount("keys", read_only=True))


def _writable_lookalike(config: Config) -> None:
    """A fault: a writable foreign mount whose target merely ends in findings."""
    volumes(config, "eve").append(
        {**mount("x", read_only=False, source="elsewhere"), "target": "/x/findings"}
    )


_FAULTS: dict[str, Callable[[Config], None]] = {
    "volumes_from": _set_eve("volumes_from", ["alice"]),
    "secrets": _set_eve("secrets", ["token"]),
    "configs": _set_eve("configs", ["settings"]),
    "env_file": _set_eve("env_file", [".env"]),
    "ports": _set_eve("ports", [{"target": 80, "published": "8080"}]),
    "networks": _set_eve("networks", {"lab": None}),
    "bind_corpus_folder": _add_eve_volume(bind("corpus", "/x")),
    "bind_keys_data_dir": _add_eve_volume(
        bind("var/lib/docker/volumes/xor-one-time-pad_keys/_data", "/x")
    ),
    "other_volume": _add_eve_volume(mount("scratch", read_only=True)),
    "tmpfs": _add_eve_volume({"type": "tmpfs", "target": "/tmp"}),
    "duplicate_findings": _add_eve_volume(mount("findings", read_only=False)),
    "foreign_env_var": _set_eve("environment", {"LOG_LEVEL": "x", "TOKEN": "y"}),
    "seed_upper_in_entrypoint": _set_eve("entrypoint", ["app", "--SEED=1"]),
    "writable_lookalike": _writable_lookalike,
    "keys_volume": _add_eve_volume(mount("keys", read_only=True)),
    "keys_by_project_name": _add_eve_volume(
        mount("secrets", read_only=True, source="xor-one-time-pad_keys")
    ),
    "messages_mount": _add_eve_volume(
        bind("corpus/messages.txt", "/app/corpus/messages.txt")
    ),
    "sample_mount": _add_eve_volume(bind("sample-folder", "/app/sample-folder")),
    "addition_mount": _add_eve_volume(bind("sample-addition", "/app/sample-addition")),
    "seed_env": _set_eve("environment", {"LOG_LEVEL": "critical", "SEED": "1"}),
    "seed_command": _set_eve("command", ["app", "break", "otp", "--seed", "1"]),
    "network": _set_eve("network_mode", None),
    "rw_capture": _capture_writable,
    "findings_elsewhere": _alice_mounts_findings,
    "verifier_rw_findings": _verifier_writes_findings,
    "wire_keys": _wire_mounts_keys,
}


def test_isolation_passes_on_the_real_compose_shape() -> None:
    # Property: the lab's own configuration (mirrored here; `make isolation`
    # audits the real one) passes every isolation check.
    checks = check_isolation(real_config())
    assert len(checks) == 10
    assert _failed(checks) == set()


@pytest.mark.parametrize(
    ("fault", "failing"),
    [
        ("keys_volume", "eve-no-keys-volume"),
        ("keys_by_project_name", "eve-no-keys-volume"),
        ("messages_mount", "eve-no-plaintext-mount"),
        ("sample_mount", "eve-no-plaintext-mount"),
        ("addition_mount", "eve-no-plaintext-mount"),
        ("addition_mount", "eve-mounts-allow-list"),
        ("seed_env", "eve-no-seed"),
        ("seed_command", "eve-no-seed"),
        ("network", "eve-no-network"),
        ("rw_capture", "eve-inputs-read-only"),
        ("rw_capture", "eve-mounts-allow-list"),
        ("findings_elsewhere", "findings-only-eve-and-verifier"),
        ("verifier_rw_findings", "findings-only-eve-and-verifier"),
        ("wire_keys", "wire-no-keys-volume"),
        ("volumes_from", "eve-no-inherited-access"),
        ("secrets", "eve-no-inherited-access"),
        ("configs", "eve-no-inherited-access"),
        ("env_file", "eve-no-inherited-access"),
        ("ports", "eve-no-network"),
        ("networks", "eve-no-network"),
        ("bind_corpus_folder", "eve-mounts-allow-list"),
        ("bind_corpus_folder", "eve-no-plaintext-mount"),
        ("bind_keys_data_dir", "eve-mounts-allow-list"),
        ("other_volume", "eve-mounts-allow-list"),
        ("tmpfs", "eve-mounts-allow-list"),
        ("duplicate_findings", "eve-mounts-allow-list"),
        ("foreign_env_var", "eve-environment-allow-list"),
        ("seed_upper_in_entrypoint", "eve-no-seed"),
        ("writable_lookalike", "eve-inputs-read-only"),
    ],
)
def test_isolation_catches_each_leak(fault: str, failing: str) -> None:
    # Property: each single leak fails exactly the check that guards against it.
    config = real_config()
    _FAULTS[fault](config)
    assert failing in _failed(check_isolation(config))


def test_isolation_leaves_the_untouched_checks_passing() -> None:
    # Property: a single leak does not make unrelated checks fail.
    config = real_config()
    service(config, "eve")["network_mode"] = None
    assert _failed(check_isolation(config)) == {"eve-no-network"}


@pytest.mark.parametrize(
    "config",
    [
        {},
        {"services": []},
        {"services": {"alice": {}}},
        {"services": {"eve": "not a mapping"}},
        {"services": {"eve": {"volumes": ["keys:/app/keys:ro"]}}},
        {"services": {"eve": {"volumes": [{"target": 3}]}}},
        {"services": {"eve": {"environment": ["SEED=1"], "volumes": "oops"}}},
    ],
)
def test_isolation_reports_malformed_input_as_one_failure(config: Config) -> None:
    # Property: input of the wrong shape is a single FAIL line, never an exception.
    checks = check_isolation(copy.deepcopy(config))
    assert len(checks) == 1
    assert not checks[0].passed
    assert checks[0].name == "compose-config"
