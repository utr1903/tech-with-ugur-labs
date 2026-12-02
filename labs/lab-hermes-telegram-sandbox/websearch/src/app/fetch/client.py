"""Fetches a page over a connection pinned to the address the guard approved.

Every hop (the first URL and each redirect target) is parsed, resolved and
checked again, and the request goes to the vetted IP itself. The hostname only
travels in the Host header and the TLS SNI, so a DNS answer that changes
between the check and the connect (DNS rebinding) cannot move the socket.
"""

from __future__ import annotations

import codecs
from dataclasses import dataclass
from urllib.parse import quote, urljoin

import httpx

from app.errors import FetchError, GuardError
from app.guard.addresses import IPAddress
from app.guard.urls import Resolver, Target, parse_target, resolve_and_check
from app.logging_setup import Logger
from app.settings import Settings

USER_AGENT = "twu-lab-websearch/1.0"
_ALLOWED_TYPES = frozenset(
    {"text/html", "text/plain", "application/json", "application/xhtml+xml"}
)
_REDIRECTS = frozenset({301, 302, 303, 307, 308})
_DEFAULT_PORTS = {"http": 80, "https": 443}
# Reserved URL characters stay as they are; spaces and non-ASCII get escaped.
_PATH_SAFE = "/?&=%:@!$'()*+,;~[]"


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


@dataclass(frozen=True)
class _Reply:
    """One HTTP exchange: either a redirect or a (capped) body."""

    status: int
    location: str | None
    content_type: str = ""
    text: str = ""
    size: int = 0
    truncated: bool = False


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


def _pinned_url(target: Target, ip: IPAddress) -> httpx.URL:
    """The vetted IP plus the target's port and path; never the raw input URL."""
    path = quote(target.path_qs, safe=_PATH_SAFE).encode("ascii")
    # raw_path keeps a path like //evil.example/x a path, not a new host.
    return httpx.URL(
        scheme=target.scheme, host=str(ip), port=target.port, raw_path=path
    )


def _host_header(target: Target) -> str:
    host = f"[{target.host}]" if ":" in target.host else target.host
    if target.port == _DEFAULT_PORTS[target.scheme]:
        return host
    return f"{host}:{target.port}"


def _media_type(response: httpx.Response) -> str:
    """The response's media type, or FetchError if it is not text."""
    header: str = response.headers.get("content-type", "")
    media = header.split(";", 1)[0].strip().lower()
    if media not in _ALLOWED_TYPES:
        raise FetchError(f"Refusing content type {media or 'missing'!r}")
    return media


def _charset(response: httpx.Response) -> str:
    """The declared charset if Python knows it, else UTF-8."""
    declared: str | None = response.charset_encoding
    name = declared or "utf-8"
    try:
        codecs.lookup(name)
    except LookupError:
        return "utf-8"
    return name


def _read_reply(response: httpx.Response, max_bytes: int) -> _Reply:
    """Reads at most `max_bytes` of the body, then stops pulling from the socket."""
    location = response.headers.get("location")
    if response.status_code in _REDIRECTS and location:
        return _Reply(status=response.status_code, location=location)
    media = _media_type(response)
    body = bytearray()
    truncated = False
    for chunk in response.iter_bytes():
        room = max_bytes - len(body)
        body += chunk[:room]
        if len(chunk) > room:
            truncated = True
            break
    return _Reply(
        status=response.status_code,
        location=None,
        content_type=media,
        text=body.decode(_charset(response), errors="replace"),
        size=len(body),
        truncated=truncated,
    )


def _exchange(
    client: httpx.Client, target: Target, ip: IPAddress, max_bytes: int
) -> _Reply:
    """Sends one GET to the pinned IP and reads the reply."""
    extensions = {"sni_hostname": target.host} if target.scheme == "https" else {}
    try:
        with client.stream(
            "GET",
            _pinned_url(target, ip),
            headers={"Host": _host_header(target)},
            extensions=extensions,
        ) as response:
            reply = _read_reply(response, max_bytes)
    except httpx.HTTPError as err:
        raise FetchError(f"Request to {target.host} failed") from err
    return reply


def _follow(
    url: str,
    *,
    settings: Settings,
    resolve: Resolver,
    transport: httpx.BaseTransport | None,
    log: Logger,
) -> tuple[FetchResult, int]:
    """Walks the redirect chain hop by hop; returns the result and bytes read."""
    with httpx.Client(
        transport=transport,
        follow_redirects=False,
        timeout=httpx.Timeout(settings.fetch_timeout_s),
        # Proxy settings from the environment would bypass the pinned address.
        trust_env=False,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        current = url
        for hop in range(settings.max_redirects + 1):
            target, ip = _vet(current, hop=hop, resolve=resolve, log=log)
            reply = _exchange(client, target, ip, settings.max_bytes)
            if reply.location is None:
                result = FetchResult(
                    url=url,
                    final_url=current,
                    status=reply.status,
                    content_type=reply.content_type,
                    text=reply.text,
                    truncated=reply.truncated,
                    redirects=hop,
                )
                return result, reply.size
            current = urljoin(current, reply.location)
    raise FetchError(f"Gave up after {settings.max_redirects} redirects")


def fetch(
    url: str,
    *,
    settings: Settings,
    resolve: Resolver,
    transport: httpx.BaseTransport | None,
    log: Logger,
) -> FetchResult:
    """Fetches `url`, re-validating every redirect hop against the SSRF guard."""
    try:
        log.info("Fetching page...", url=url)
        result, size = _follow(
            url, settings=settings, resolve=resolve, transport=transport, log=log
        )
    except Exception:
        log.exception("Fetching page failed.", url=url)
        raise
    else:
        log.info(
            "Fetching page succeeded.",
            url=url,
            final_url=result.final_url,
            status=result.status,
            hops=result.redirects + 1,
            bytes=size,
            truncated=result.truncated,
        )
        return result
