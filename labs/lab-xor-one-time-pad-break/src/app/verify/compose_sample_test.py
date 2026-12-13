"""A rendered Compose configuration shaped like `docker compose config`.

Test support for `make isolation`, kept on the test side (it holds no
tests of its own): the audit's tests start from this mirror of the
lab's compose.yaml and break one wall at a time. The real file is
audited by `make isolation` itself.
"""

from __future__ import annotations

type Config = dict[str, object]


def mount(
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


def bind(source: str, target: str) -> dict[str, object]:
    """One read-only bind mount in the rendered shape."""
    return {
        "type": "bind",
        "source": f"/host/lab/{source}",
        "target": target,
        "read_only": True,
        "bind": {},
    }


def real_config() -> Config:
    """A configuration mirroring the lab's compose.yaml."""
    return {
        "name": "xor-one-time-pad",
        "services": {
            "wire": {
                "network_mode": None,
                "command": ["app", "relay"],
                "environment": {"LOG_LEVEL": "info"},
                "volumes": [mount("capture", read_only=False)],
            },
            "alice": {
                "environment": {"LOG_LEVEL": "critical"},
                "volumes": [
                    mount("keys", read_only=False),
                    bind("corpus/messages.txt", "/app/corpus/messages.txt"),
                ],
            },
            "eve": {
                "network_mode": "none",
                "command": None,
                "environment": {"LOG_LEVEL": "critical"},
                "volumes": [
                    mount("capture", read_only=True),
                    mount("disk", read_only=True),
                    mount("findings", read_only=False),
                ],
            },
            "verifier": {
                "network_mode": "none",
                "environment": {"LOG_LEVEL": "critical"},
                "volumes": [
                    mount("keys", read_only=True),
                    mount("capture", read_only=True),
                    mount("disk", read_only=True),
                    mount("findings", read_only=True),
                    bind("corpus/messages.txt", "/app/corpus/messages.txt"),
                    bind("sample-folder", "/app/sample-folder"),
                    bind("sample-addition", "/app/sample-addition"),
                ],
            },
            "vault": {
                "network_mode": "none",
                "environment": {"LOG_LEVEL": "critical"},
                "volumes": [
                    mount("keys", read_only=True),
                    mount("disk", read_only=False),
                    bind("sample-folder", "/app/sample-folder"),
                    bind("sample-addition", "/app/sample-addition"),
                ],
            },
        },
        "volumes": {
            "keys": {"name": "xor-one-time-pad_keys"},
            "capture": {"name": "xor-one-time-pad_capture"},
            "disk": {"name": "xor-one-time-pad_disk"},
            "findings": {"name": "xor-one-time-pad_findings"},
        },
    }


def service(config: Config, name: str) -> dict[str, object]:
    """The mutable service `name` of a configuration built by `real_config`."""
    services = config["services"]
    assert isinstance(services, dict)
    service = services[name]
    assert isinstance(service, dict)
    return service


def volumes(config: Config, name: str) -> list[dict[str, object]]:
    """The mutable volume list of service `name`."""
    volumes = service(config, name)["volumes"]
    assert isinstance(volumes, list)
    return volumes
