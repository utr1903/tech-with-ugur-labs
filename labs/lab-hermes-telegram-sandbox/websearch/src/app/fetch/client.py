"""Fetches a page over a connection pinned to the address the guard approved.

Every hop (the first URL and each redirect target) is parsed, resolved and
checked again, and the request goes to the vetted IP itself. The hostname only
travels in the Host header and the TLS SNI, so a DNS answer that changes
between the check and the connect (DNS rebinding) cannot move the socket.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from urllib.parse import urljoin

import httpx

from app.errors import FetchError, GuardError
from app.fetch.request import Clock, Deadline, exchange
from app.guard.addresses import IPAddress
from app.guard.urls import Resolver, Target, parse_target, resolve_and_check
from app.logging_setup import Logger
from app.settings import Settings

USER_AGENT = "twu-lab-websearch/1.0"


@dataclass(frozen=True)
class FetchResult:
    """A fetched page, decoded to text and possibly cut at the byte cap."""

    url: str
    final_url: str
    status: int
    content_type: str
    text: str
    truncated: bool
    redirects: int


@dataclass
class _Progress:
    """How far a fetch got; mutable so the failure log can report it."""

    hops: int = 0
    size: int = 0


def _vet(
    url: str, *, hop: int, resolve: Resolver, log: Logger
) -> tuple[Target, IPAddress]:
    """Applies the SSRF guard to one hop and returns where to connect."""
    try:
        target = parse_target(url)
        ip = resolve_and_check(target, resolve)
    except GuardError:
        log.warning("Fetch hop refused.", url=url, hop=hop)
        raise
    except (OSError, UnicodeError) as err:
        log.warning("Fetch hop could not be resolved.", url=url, hop=hop)
        raise FetchError(f"Could not resolve the host of hop {hop}") from err
    return target, ip


def _new_client(transport: httpx.BaseTransport | None) -> httpx.Client:
    return httpx.Client(
        transport=transport,
        follow_redirects=False,
        # Proxy settings from the environment would bypass the pinned address.
        trust_env=False,
        # Never reuse a connection: each hop connects to its own vetted IP.
        limits=httpx.Limits(max_keepalive_connections=0),
        headers={"User-Agent": USER_AGENT},
    )


def _follow(
    url: str,
    *,
    settings: Settings,
    resolve: Resolver,
    transport: httpx.BaseTransport | None,
    deadline: Deadline,
    progress: _Progress,
    log: Logger,
) -> FetchResult:
    """Walks the redirect chain hop by hop under one shared deadline."""
    with _new_client(transport) as client:
        current = url
        for hop in range(settings.max_redirects + 1):
            deadline.remaining()
            progress.hops = hop + 1
            target, ip = _vet(current, hop=hop, resolve=resolve, log=log)
            reply = exchange(
                client, target, ip, max_bytes=settings.max_bytes, deadline=deadline
            )
            if reply.location is None:
                progress.size = reply.size
                return FetchResult(
                    url=url,
                    final_url=current,
                    status=reply.status,
                    content_type=reply.content_type,
                    text=reply.text,
                    truncated=reply.truncated,
                    redirects=hop,
                )
            current = urljoin(current, reply.location)
    raise FetchError(f"Gave up after {settings.max_redirects} redirects")


def fetch(
    url: str,
    *,
    settings: Settings,
    resolve: Resolver,
    transport: httpx.BaseTransport | None,
    log: Logger,
    clock: Clock = time.monotonic,
) -> FetchResult:
    """Fetches `url`, re-validating every redirect hop against the SSRF guard."""
    deadline = Deadline(
        at=clock() + settings.fetch_timeout_s,
        budget_s=settings.fetch_timeout_s,
        clock=clock,
    )
    progress = _Progress()
    try:
        log.info("Fetching page...", url=url)
        result = _follow(
            url,
            settings=settings,
            resolve=resolve,
            transport=transport,
            deadline=deadline,
            progress=progress,
            log=log,
        )
    except Exception:
        log.exception("Fetching page failed.", url=url, hops=progress.hops)
        raise
    else:
        log.info(
            "Fetching page succeeded.",
            url=url,
            final_url=result.final_url,
            status=result.status,
            hops=progress.hops,
            bytes=progress.size,
            truncated=result.truncated,
        )
        return result
