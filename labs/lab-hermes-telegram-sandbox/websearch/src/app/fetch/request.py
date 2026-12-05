"""One HTTP exchange with a pinned address: build the request, read a capped reply.

The request URL is built from the vetted IP, port and path only. The body is
read uncompressed, under a byte cap and a deadline shared by the whole fetch.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import quote

import httpx

from app.errors import FetchError
from app.guard.addresses import IPAddress
from app.guard.urls import Target

_ALLOWED_TYPES = frozenset(
    {"text/html", "text/plain", "application/json", "application/xhtml+xml"}
)
_REDIRECTS = frozenset({301, 302, 303, 307, 308})
_DEFAULT_PORTS = {"http": 80, "https": 443}
# Reserved URL characters stay as they are; spaces and non-ASCII get escaped.
_PATH_SAFE = "/?&=%:@!$'()*+,;~[]"
# Compressed bodies are refused: a few hundred bytes of nested gzip can expand
# to gigabytes before any byte cap gets a chance to look at them.
REQUEST_HEADERS = {"Accept-Encoding": "identity", "Connection": "close"}

type Clock = Callable[[], float]


@dataclass(frozen=True)
class Deadline:
    """One time budget for a whole fetch, across every hop and every read."""

    at: float
    budget_s: float
    clock: Clock

    def remaining(self) -> float:
        """Seconds left, or FetchError once the budget is spent."""
        left = self.at - self.clock()
        if left <= 0:
            raise FetchError(f"Fetch exceeded {self.budget_s} s")
        return left


@dataclass(frozen=True)
class Reply:
    """One HTTP exchange: either a redirect or a (capped) body."""

    status: int
    location: str | None
    content_type: str = ""
    text: str = ""
    size: int = 0
    truncated: bool = False


def pinned_url(target: Target, ip: IPAddress) -> httpx.URL:
    """The vetted IP plus the target's port and path; never the raw input URL."""
    path = quote(target.path_qs, safe=_PATH_SAFE).encode("ascii")
    # raw_path keeps a path like //evil.example/x a path, not a new host.
    return httpx.URL(
        scheme=target.scheme, host=str(ip), port=target.port, raw_path=path
    )


def host_header(target: Target) -> str:
    """The Host header: normalised name, port only when it is not the default."""
    host = f"[{target.host}]" if ":" in target.host else target.host
    if target.port == _DEFAULT_PORTS[target.scheme]:
        return host
    return f"{host}:{target.port}"


def _media_type(response: httpx.Response) -> str:
    """The response's media type, or FetchError if it is not plain text."""
    header: str = response.headers.get("content-type", "")
    media = header.split(";", 1)[0].strip().lower()
    if media not in _ALLOWED_TYPES:
        raise FetchError(f"Refusing content type {media or 'missing'!r}")
    encoding: str = response.headers.get("content-encoding", "")
    if encoding.strip().lower() not in ("", "identity"):
        raise FetchError(f"Refusing content encoding {encoding!r}")
    return media


def _decode(body: bytes, response: httpx.Response) -> str:
    """Decodes with the declared charset, or UTF-8 if that charset cannot.

    A page picks its own charset label: base64, rot13, idna or undefined are
    all codec names Python knows but cannot use to decode a page.
    """
    declared: str | None = response.charset_encoding
    if declared is None:
        return body.decode("utf-8", errors="replace")
    try:
        text = body.decode(declared, errors="replace")
    except (UnicodeError, LookupError):
        return body.decode("utf-8", errors="replace")
    return text


def _read_reply(response: httpx.Response, max_bytes: int, deadline: Deadline) -> Reply:
    """Reads at most `max_bytes`, then stops pulling from the socket."""
    location = response.headers.get("location")
    if response.status_code in _REDIRECTS and location:
        return Reply(status=response.status_code, location=location)
    media = _media_type(response)
    body = bytearray()
    truncated = False
    for chunk in response.iter_bytes():
        deadline.remaining()
        room = max_bytes - len(body)
        body += chunk[:room]
        if len(chunk) > room:
            truncated = True
            break
    return Reply(
        status=response.status_code,
        location=None,
        content_type=media,
        text=_decode(bytes(body), response),
        size=len(body),
        truncated=truncated,
    )


def exchange(
    client: httpx.Client,
    target: Target,
    ip: IPAddress,
    *,
    max_bytes: int,
    deadline: Deadline,
) -> Reply:
    """Sends one GET to the pinned IP and reads the reply."""
    extensions = {"sni_hostname": target.host} if target.scheme == "https" else {}
    try:
        with client.stream(
            "GET",
            pinned_url(target, ip),
            headers={**REQUEST_HEADERS, "Host": host_header(target)},
            extensions=extensions,
            # Each blocking read is capped by the budget left when the request
            # starts; the deadline is re-checked between chunks, so a fetch can
            # overrun its budget by at most one read timeout.
            timeout=httpx.Timeout(deadline.remaining()),
        ) as response:
            reply = _read_reply(response, max_bytes, deadline)
    except (httpx.HTTPError, httpx.InvalidURL) as err:
        raise FetchError(f"Request to {target.host} failed") from err
    return reply
