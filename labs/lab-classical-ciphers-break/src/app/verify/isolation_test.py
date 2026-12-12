"""Checks for the isolation audit of the rendered Compose configuration."""

from __future__ import annotations

import copy
from collections.abc import Callable

import pytest

from app.verify.checks import Check
from app.verify.isolation import check_isolation

type Config = dict[str, object]


def _mount(
    name: str, *, read_only: bool, source: str | None = None
) -> dict[str, object]:
    """One volume mount in the shape `docker compose config` renders."""
    return {
        "type": "volume",
        "source": source or name,
        "target": f"/app/{name}",
        "read_only": read_only,
        "volume": {},
    }


def _bind(source: str, target: str) -> dict[str, object]:
    """One read-only bind mount in the rendered shape."""
    return {
        "type": "bind",
        "source": f"/host/lab/{source}",
        "target": target,
        "read_only": True,
        "bind": {},
    }


def _real() -> Config:
    """A configuration mirroring the lab's compose.yaml."""
    return {
        "name": "classical-ciphers",
        "services": {
            "wire": {
                "network_mode": None,
                "command": ["app", "relay"],
                "environment": {"LOG_LEVEL": "info"},
                "volumes": [_mount("capture", read_only=False)],
            },
            "alice": {
                "environment": {"LOG_LEVEL": "critical"},
                "volumes": [
                    _mount("keys", read_only=False),
                    _bind("corpus/messages.txt", "/app/corpus/messages.txt"),
                ],
            },
            "eve": {
                "network_mode": "none",
                "command": None,
                "environment": {"LOG_LEVEL": "critical"},
                "volumes": [
                    _mount("capture", read_only=True),
                    _mount("disk", read_only=True),
                    _mount("findings", read_only=False),
                ],
            },
            "verifier": {
                "network_mode": "none",
                "environment": {"LOG_LEVEL": "critical"},
                "volumes": [
                    _mount("keys", read_only=True),
                    _mount("capture", read_only=True),
                    _mount("disk", read_only=True),
                    _mount("findings", read_only=True),
                    _bind("corpus/messages.txt", "/app/corpus/messages.txt"),
                    _bind("sample-folder", "/app/sample-folder"),
                ],
            },
        },
        "volumes": {
            "keys": {"name": "classical-ciphers_keys"},
            "capture": {"name": "classical-ciphers_capture"},
            "disk": {"name": "classical-ciphers_disk"},
            "findings": {"name": "classical-ciphers_findings"},
        },
    }


def _service(config: Config, name: str) -> dict[str, object]:
    """The mutable service `name` of a configuration built by `_real`."""
    services = config["services"]
    assert isinstance(services, dict)
    service = services[name]
    assert isinstance(service, dict)
    return service


def _volumes(config: Config, name: str) -> list[dict[str, object]]:
    """The mutable volume list of service `name`."""
    volumes = _service(config, name)["volumes"]
    assert isinstance(volumes, list)
    return volumes


def _failed(checks: tuple[Check, ...]) -> set[str]:
    """The names of the checks that failed."""
    return {c.name for c in checks if not c.passed}


def _add_eve_volume(mount: dict[str, object]) -> Callable[[Config], None]:
    """A fault that gives Eve one more mount."""
    return lambda config: _volumes(config, "eve").append(mount)


def _set_eve(field: str, value: object) -> Callable[[Config], None]:
    """A fault that sets one field of Eve's service."""
    return lambda config: _service(config, "eve").__setitem__(field, value)


def _capture_writable(config: Config) -> None:
    """A fault that makes Eve's capture mount writable."""
    _volumes(config, "eve")[0] = _mount("capture", read_only=False)


def _alice_mounts_findings(config: Config) -> None:
    """A fault that lets alice mount the findings."""
    _volumes(config, "alice").append(_mount("findings", read_only=False))


def _verifier_writes_findings(config: Config) -> None:
    """A fault that makes the verifier's findings mount writable."""
    _volumes(config, "verifier")[3] = _mount("findings", read_only=False)


def _wire_mounts_keys(config: Config) -> None:
    """A fault that gives the wire the keys."""
    _volumes(config, "wire").append(_mount("keys", read_only=True))


def _writable_lookalike(config: Config) -> None:
    """A fault: a writable foreign mount whose target merely ends in findings."""
    _volumes(config, "eve").append(
        {**_mount("x", read_only=False, source="elsewhere"), "target": "/x/findings"}
    )


_FAULTS: dict[str, Callable[[Config], None]] = {
    "volumes_from": _set_eve("volumes_from", ["alice"]),
    "secrets": _set_eve("secrets", ["token"]),
    "configs": _set_eve("configs", ["settings"]),
    "env_file": _set_eve("env_file", [".env"]),
    "ports": _set_eve("ports", [{"target": 80, "published": "8080"}]),
    "networks": _set_eve("networks", {"lab": None}),
    "bind_corpus_folder": _add_eve_volume(_bind("corpus", "/x")),
    "bind_keys_data_dir": _add_eve_volume(
        _bind("var/lib/docker/volumes/classical-ciphers_keys/_data", "/x")
    ),
    "other_volume": _add_eve_volume(_mount("scratch", read_only=True)),
    "tmpfs": _add_eve_volume({"type": "tmpfs", "target": "/tmp"}),
    "duplicate_findings": _add_eve_volume(_mount("findings", read_only=False)),
    "foreign_env_var": _set_eve("environment", {"LOG_LEVEL": "x", "TOKEN": "y"}),
    "seed_upper_in_entrypoint": _set_eve("entrypoint", ["app", "--SEED=1"]),
    "writable_lookalike": _writable_lookalike,
    "keys_volume": _add_eve_volume(_mount("keys", read_only=True)),
    "keys_by_project_name": _add_eve_volume(
        _mount("secrets", read_only=True, source="classical-ciphers_keys")
    ),
    "messages_mount": _add_eve_volume(
        _bind("corpus/messages.txt", "/app/corpus/messages.txt")
    ),
    "sample_mount": _add_eve_volume(_bind("sample-folder", "/app/sample-folder")),
    "seed_env": _set_eve("environment", {"LOG_LEVEL": "critical", "SEED": "1"}),
    "seed_command": _set_eve("command", ["app", "break", "caesar", "--seed", "1"]),
    "network": _set_eve("network_mode", None),
    "rw_capture": _capture_writable,
    "findings_elsewhere": _alice_mounts_findings,
    "verifier_rw_findings": _verifier_writes_findings,
    "wire_keys": _wire_mounts_keys,
}


def test_isolation_passes_on_the_real_compose_shape() -> None:
    # Property: the lab's own configuration passes every isolation check.
    checks = check_isolation(_real())
    assert len(checks) == 10
    assert _failed(checks) == set()


@pytest.mark.parametrize(
    ("fault", "failing"),
    [
        ("keys_volume", "eve-no-keys-volume"),
        ("keys_by_project_name", "eve-no-keys-volume"),
        ("messages_mount", "eve-no-plaintext-mount"),
        ("sample_mount", "eve-no-plaintext-mount"),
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
    config = _real()
    _FAULTS[fault](config)
    assert failing in _failed(check_isolation(config))


def test_isolation_leaves_the_untouched_checks_passing() -> None:
    # Property: a single leak does not make unrelated checks fail.
    config = _real()
    _service(config, "eve")["network_mode"] = None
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
