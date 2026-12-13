"""Fixtures for the command tests: a settings object per test, a live
relay and receiver on loopback, and a way to run the whole program.
"""

from __future__ import annotations

import dataclasses
import logging
import socket
import sys
import threading
from collections.abc import Callable, Iterator
from functools import partial
from pathlib import Path

import pytest
import structlog

from app import __main__ as entry
from app.commands.invoke import Invoke
from app.logging_setup import Logger
from app.net import bob, wire
from app.net.listener import accept_loop, open_listener, stop_listener
from app.settings import Settings, load_settings


@pytest.fixture
def settings(
    tmp_path: Path,
    statistics_file: Path,
    messages_file: Path,
    sample_folder: Path,
    sample_addition: Path,
) -> Settings:
    """Settings whose folders all live under the test's own directory."""
    return dataclasses.replace(
        load_settings(),
        keys_dir=tmp_path / "keys",
        capture_dir=tmp_path / "capture",
        disk_dir=tmp_path / "disk",
        findings_dir=tmp_path / "findings",
        output_dir=tmp_path / "output",
        sample_dir=sample_folder,
        sample_addition_dir=sample_addition,
        statistics_file=statistics_file,
        messages_file=messages_file,
        wire_host="127.0.0.1",
        bob_host="127.0.0.1",
    )


def _silent_logger() -> Logger:
    """A logger that drops every call and never touches stdout."""
    # The servers' threads log at moments no test controls: before the
    # program configures logging (the default setup prints to stdout),
    # or after the test has read its captured output. Any such line would
    # land in the output a test asserts on. This logger has no output at
    # all (its sink, ReturnLogger, returns the line instead of printing
    # it), so what a thread does can never reach stdout.
    logger: Logger = structlog.wrap_logger(
        structlog.ReturnLogger(),
        wrapper_class=structlog.make_filtering_bound_logger(logging.CRITICAL),
    )
    return logger


def _serve(
    handle: Callable[[socket.socket], None], log: Logger
) -> tuple[int, socket.socket]:
    """Runs `handle` per session in a daemon thread; returns port and listener."""
    listener = open_listener(0)
    thread = threading.Thread(
        target=accept_loop, args=(listener, handle), kwargs={"log": log}
    )
    # Daemon: a server blocked in accept must not keep pytest alive.
    thread.daemon = True
    thread.start()
    return int(listener.getsockname()[1]), listener


@pytest.fixture
def live(settings: Settings) -> Iterator[Settings]:
    """Settings pointing at a running relay in front of a running receiver."""
    # One silent logger for both servers and their threads (see above).
    log = _silent_logger()
    bob_port, bob_listener = _serve(
        partial(bob.handle_session, keys_dir=settings.keys_dir, log=log), log
    )
    wire_port, wire_listener = _serve(
        partial(
            wire.handle_session,
            upstream_host="127.0.0.1",
            upstream_port=bob_port,
            capture_dir=settings.capture_dir,
            log=log,
        ),
        log,
    )
    yield dataclasses.replace(settings, bob_port=bob_port, wire_port=wire_port)
    stop_listener(bob_listener)
    stop_listener(wire_listener)


@pytest.fixture
def invoke(monkeypatch: pytest.MonkeyPatch) -> Invoke:
    """Runs `main()` as `app <args>` against the given settings."""

    def run(settings: Settings, *argv: str) -> int:
        """Points `main` at `settings`, then runs it as `app <argv>`."""
        # `main` reads its settings from the environment, as in a container.
        env = {
            "KEYS_DIR": settings.keys_dir,
            "CAPTURE_DIR": settings.capture_dir,
            "DISK_DIR": settings.disk_dir,
            "FINDINGS_DIR": settings.findings_dir,
            "OUTPUT_DIR": settings.output_dir,
            "SAMPLE_DIR": settings.sample_dir,
            "SAMPLE_ADDITION_DIR": settings.sample_addition_dir,
            "STATISTICS_FILE": settings.statistics_file,
            "MESSAGES_FILE": settings.messages_file,
            "BOB_HOST": settings.bob_host,
            "BOB_PORT": settings.bob_port,
            "WIRE_HOST": settings.wire_host,
            "WIRE_PORT": settings.wire_port,
        }
        for name, value in env.items():
            monkeypatch.setenv(name, str(value))
        monkeypatch.setenv("LOG_LEVEL", "critical")
        monkeypatch.setattr(sys, "argv", ["app", *argv])
        return entry.main()

    return run
