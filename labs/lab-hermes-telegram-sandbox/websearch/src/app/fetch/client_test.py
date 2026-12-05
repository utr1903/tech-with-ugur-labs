from __future__ import annotations

import gzip
import socket
from collections.abc import Callable, Iterator, Sequence

import httpx
import pytest
from structlog.testing import capture_logs

from app.errors import FetchError, GuardError
from app.fetch.client import USER_AGENT, FetchResult, fetch
from app.logging_setup import get_logger
from app.settings import Settings

_PUBLIC = "93.184.215.14"
_OTHER_PUBLIC = "93.184.215.15"

type Handler = Callable[[httpx.Request], httpx.Response]


def _settings(*, max_bytes: int = 2_000_000, max_redirects: int = 5) -> Settings:
    return Settings(
        searxng_url="http://searxng:8080",
        host="0.0.0.0",
        port=8000,
        fetch_timeout_s=7.5,
        max_bytes=max_bytes,
        max_redirects=max_redirects,
    )


class FakeResolver:
    """Answers from a table and remembers every lookup."""

    def __init__(self, answers: dict[str, list[Sequence[str]]]) -> None:
        self._answers = answers
        self.calls: list[tuple[str, int]] = []

    def __call__(self, host: str, port: int) -> Sequence[str]:
        self.calls.append((host, port))
        queue = self._answers[host]
        return queue.pop(0) if len(queue) > 1 else queue[0]


class FakeClock:
    """A monotonic clock that only moves when a test moves it."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class Recorder:
    """A MockTransport handler that keeps every request it saw."""

    def __init__(self, handler: Handler) -> None:
        self._handler = handler
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self._handler(request)


def _html(body: str = "<p>hi</p>") -> httpx.Response:
    return httpx.Response(
        200, headers={"Content-Type": "text/html; charset=utf-8"}, text=body
    )


def _run(
    url: str,
    handler: Handler,
    resolver: FakeResolver | None = None,
    settings: Settings | None = None,
) -> tuple[FetchResult, Recorder]:
    recorder = Recorder(handler)
    result = fetch(
        url,
        settings=settings or _settings(),
        resolve=resolver or FakeResolver({"example.com": [[_PUBLIC]]}),
        transport=httpx.MockTransport(recorder),
        log=get_logger(),
        clock=FakeClock(),
    )
    return result, recorder


def _fails(url: str, handler: Handler) -> None:
    fetch(
        url,
        settings=_settings(),
        resolve=FakeResolver({"example.com": [[_PUBLIC]]}),
        transport=httpx.MockTransport(handler),
        log=get_logger(),
        clock=FakeClock(),
    )


def test_requests_pinned_ip_with_host_header() -> None:
    url = "http://Example.com./a/b?q=1#frag"
    result, recorder = _run(url, lambda _: _html())

    (request,) = recorder.requests
    assert request.url.host == _PUBLIC
    assert request.url.scheme == "http"
    assert request.url.raw_path == b"/a/b?q=1"
    assert request.headers["Host"] == "example.com"
    assert request.headers["User-Agent"] == USER_AGENT == "lab-websearch/1.0"
    assert all(str(r.url) != url for r in recorder.requests)
    assert "sni_hostname" not in request.extensions
    assert result.url == url
    assert result.status == 200
    assert result.redirects == 0


def test_double_slash_path_stays_a_path() -> None:
    _, recorder = _run("http://example.com//evil.example/x", lambda _: _html())

    (request,) = recorder.requests
    assert request.url.host == _PUBLIC
    assert request.url.raw_path == b"//evil.example/x"
    assert request.headers["Host"] == "example.com"


def test_non_ascii_path_is_percent_encoded() -> None:
    _, recorder = _run("http://example.com/a b/ü?x=ü", lambda _: _html())

    assert recorder.requests[0].url.raw_path == b"/a%20b/%C3%BC?x=%C3%BC"


def test_ipv6_pinned_address_is_bracketed() -> None:
    resolver = FakeResolver({"example.com": [["2606:4700::1111"]]})
    _, recorder = _run("https://example.com/", lambda _: _html(), resolver)

    (request,) = recorder.requests
    assert request.url.netloc == b"[2606:4700::1111]"
    assert request.headers["Host"] == "example.com"


def test_non_default_port_kept_in_host_header() -> None:
    _, recorder = _run("https://example.com:80/", lambda _: _html())

    (request,) = recorder.requests
    assert request.url.port == 80
    assert request.headers["Host"] == "example.com:80"


def test_https_sets_sni_extension() -> None:
    _, recorder = _run("https://example.com/", lambda _: _html())

    (request,) = recorder.requests
    assert request.url.scheme == "https"
    assert request.url.host == _PUBLIC
    assert request.extensions["sni_hostname"] == "example.com"


def test_timeout_comes_from_settings() -> None:
    _, recorder = _run("https://example.com/", lambda _: _html())

    assert recorder.requests[0].extensions["timeout"] == {
        "connect": 7.5,
        "read": 7.5,
        "write": 7.5,
        "pool": 7.5,
    }


def _redirect(location: str, status: int = 302) -> httpx.Response:
    return httpx.Response(status, headers={"Location": location})


def test_redirect_to_private_refused() -> None:
    recorder = Recorder(lambda _: _redirect("http://169.254.169.254/"))
    with capture_logs() as logs, pytest.raises(GuardError):
        fetch(
            "https://example.com/start",
            settings=_settings(),
            resolve=FakeResolver({"example.com": [[_PUBLIC]]}),
            transport=httpx.MockTransport(recorder),
            log=get_logger(),
        )
    assert len(recorder.requests) == 1
    refusals = [e for e in logs if e["event"] == "Fetch hop refused."]
    assert [e["hop"] for e in refusals] == [1]
    assert logs[-1]["event"] == "Fetching page failed."


def test_redirect_relative_location_revalidated() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.raw_path == b"/a/start":
            return _redirect("../next?x=1", 301)
        return _html("<p>done</p>")

    resolver = FakeResolver({"example.com": [[_PUBLIC], [_OTHER_PUBLIC]]})
    result, recorder = _run("https://example.com/a/start", handler, resolver)

    assert resolver.calls == [("example.com", 443), ("example.com", 443)]
    assert [r.url.raw_path for r in recorder.requests] == [b"/a/start", b"/next?x=1"]
    assert recorder.requests[1].url.host == _OTHER_PUBLIC
    assert result.final_url == "https://example.com/next?x=1"
    assert result.redirects == 1
    assert "done" in result.text


def test_redirect_rebinding_to_private_refused() -> None:
    resolver = FakeResolver({"example.com": [[_PUBLIC], ["10.0.0.1"]]})
    recorder = Recorder(lambda _: _redirect("/again"))
    with pytest.raises(GuardError):
        fetch(
            "https://example.com/",
            settings=_settings(),
            resolve=resolver,
            transport=httpx.MockTransport(recorder),
            log=get_logger(),
        )
    assert len(recorder.requests) == 1


def test_redirect_limit() -> None:
    recorder = Recorder(lambda _: _redirect("/loop"))
    with pytest.raises(FetchError, match="redirect"):
        fetch(
            "https://example.com/",
            settings=_settings(max_redirects=3),
            resolve=FakeResolver({"example.com": [[_PUBLIC]]}),
            transport=httpx.MockTransport(recorder),
            log=get_logger(),
        )
    assert len(recorder.requests) == 4


def test_redirect_without_location_is_returned() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(304, headers={"Content-Type": "text/plain"})

    result, _ = _run("https://example.com/", handler)
    assert result.status == 304
    assert result.redirects == 0


def test_body_cap_stops_reading() -> None:
    chunk = b"a" * 65_536
    total_chunks = 48  # 3 MiB
    pulled: list[int] = []

    def body() -> Iterator[bytes]:
        for i in range(total_chunks):
            pulled.append(i)
            yield chunk

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, headers={"Content-Type": "text/plain"}, stream=_Stream(body())
        )

    result, _ = _run(
        "https://example.com/", handler, settings=_settings(max_bytes=1_000_000)
    )

    assert result.truncated is True
    assert len(result.text) == 1_000_000
    assert len(pulled) < total_chunks
    assert len(pulled) * len(chunk) <= 1_000_000 + len(chunk)


def test_small_body_not_truncated() -> None:
    result, _ = _run("https://example.com/", lambda _: _html("<p>ok</p>"))
    assert result.truncated is False
    assert result.text == "<p>ok</p>"
    assert result.content_type == "text/html"


class _Stream(httpx.SyncByteStream):
    def __init__(self, chunks: Iterator[bytes]) -> None:
        self._chunks = chunks

    def __iter__(self) -> Iterator[bytes]:
        return self._chunks


def test_timeout_raises_fetch_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    with pytest.raises(FetchError) as err:
        _fails("https://example.com/", handler)
    assert isinstance(err.value.__cause__, httpx.ReadTimeout)


def test_connect_error_raises_fetch_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(FetchError) as err:
        _fails("https://example.com/", handler)
    assert isinstance(err.value.__cause__, httpx.ConnectError)


def test_resolver_failure_raises_fetch_error() -> None:
    def resolve(host: str, port: int) -> Sequence[str]:
        raise socket.gaierror(f"no such host {host}:{port}")

    recorder = Recorder(lambda _: _html())
    with pytest.raises(FetchError) as err:
        fetch(
            "https://example.com/",
            settings=_settings(),
            resolve=resolve,
            transport=httpx.MockTransport(recorder),
            log=get_logger(),
        )
    assert isinstance(err.value.__cause__, socket.gaierror)
    assert recorder.requests == []


def test_guard_error_propagates_without_request() -> None:
    recorder = Recorder(lambda _: _html())
    with pytest.raises(GuardError):
        fetch(
            "http://10.0.0.1/",
            settings=_settings(),
            resolve=FakeResolver({}),
            transport=httpx.MockTransport(recorder),
            log=get_logger(),
        )
    assert recorder.requests == []


@pytest.mark.parametrize("content_type", ["image/png", "application/octet-stream", ""])
def test_rejects_binary_content_type(content_type: str) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, headers={"Content-Type": content_type}, content=b"\x89PNG"
        )

    with pytest.raises(FetchError, match="content type"):
        _fails("https://example.com/", handler)


@pytest.mark.parametrize(
    "content_type",
    ["text/plain", "Application/JSON", "application/xhtml+xml; charset=utf-8"],
)
def test_accepts_text_content_types(content_type: str) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"Content-Type": content_type}, content=b"x")

    result, _ = _run("https://example.com/", handler)
    assert result.text == "x"


def test_declared_charset_is_used() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"Content-Type": "text/plain; charset=iso-8859-1"},
            content="café".encode("latin-1"),
        )

    result, _ = _run("https://example.com/", handler)
    assert result.text == "café"


def test_success_is_logged_with_hops_and_bytes() -> None:
    with capture_logs() as logs:
        _run("https://example.com/", lambda _: _html("<p>hi</p>"))
    events = [e["event"] for e in logs]
    assert events[0] == "Fetching page..."
    success = logs[-1]
    assert success["event"] == "Fetching page succeeded."
    assert success["hops"] == 1
    assert success["bytes"] == len(b"<p>hi</p>")


def test_asks_for_uncompressed_body_on_fresh_connections() -> None:
    _, recorder = _run("https://example.com/", lambda _: _html())

    assert recorder.requests[0].headers["Accept-Encoding"] == "identity"
    assert recorder.requests[0].headers["Connection"] == "close"


def test_double_gzip_body_refused() -> None:
    bomb = gzip.compress(gzip.compress(b"\0" * 5_000_000))

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"Content-Type": "text/plain", "Content-Encoding": "gzip, gzip"},
            content=bomb,
        )

    with pytest.raises(FetchError, match="encoding"):
        _fails("https://example.com/", handler)


def test_identity_content_encoding_accepted() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"Content-Type": "text/plain", "Content-Encoding": "Identity"},
            content=b"plain",
        )

    result, _ = _run("https://example.com/", handler)
    assert result.text == "plain"


def test_slow_body_hits_total_deadline() -> None:
    clock = FakeClock()
    pulled: list[int] = []

    def drip() -> Iterator[bytes]:
        for i in range(100):
            pulled.append(i)
            clock.now += 1.0
            yield b"a"

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, headers={"Content-Type": "text/plain"}, stream=_Stream(drip())
        )

    with pytest.raises(FetchError, match=r"exceeded 7\.5 s"):
        fetch(
            "https://example.com/",
            settings=_settings(),
            resolve=FakeResolver({"example.com": [[_PUBLIC]]}),
            transport=httpx.MockTransport(handler),
            log=get_logger(),
            clock=clock,
        )
    assert len(pulled) <= 9


def test_slow_redirect_chain_hits_total_deadline() -> None:
    clock = FakeClock()

    def handler(_: httpx.Request) -> httpx.Response:
        clock.now += 5.0
        return _redirect("/next")

    recorder = Recorder(handler)
    with pytest.raises(FetchError, match="exceeded"):
        fetch(
            "https://example.com/",
            settings=_settings(),
            resolve=FakeResolver({"example.com": [[_PUBLIC]]}),
            transport=httpx.MockTransport(recorder),
            log=get_logger(),
            clock=clock,
        )
    assert len(recorder.requests) == 2


def test_request_timeout_is_remaining_budget() -> None:
    clock = FakeClock()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.raw_path == b"/next":
            return _html()
        clock.now += 5.0
        return _redirect("/next")

    recorder = Recorder(handler)
    fetch(
        "https://example.com/",
        settings=_settings(),
        resolve=FakeResolver({"example.com": [[_PUBLIC]]}),
        transport=httpx.MockTransport(recorder),
        log=get_logger(),
        clock=clock,
    )
    assert recorder.requests[1].extensions["timeout"]["read"] == 2.5


@pytest.mark.parametrize(
    "charset", ["base64", "rot13", "zlib", "no-such-codec", "idna", "undefined"]
)
def test_non_text_charset_falls_back_to_utf8(charset: str) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"Content-Type": f"text/plain; charset={charset}"},
            content="caf\u00e9".encode(),
        )

    result, _ = _run("https://example.com/", handler)
    assert result.text == "caf\u00e9"


def test_overlong_path_raises_fetch_error() -> None:
    recorder = Recorder(lambda _: _html())
    with pytest.raises(FetchError) as err:
        fetch(
            "https://example.com/" + "a" * 70_000,
            settings=_settings(),
            resolve=FakeResolver({"example.com": [[_PUBLIC]]}),
            transport=httpx.MockTransport(recorder),
            log=get_logger(),
            clock=FakeClock(),
        )
    assert isinstance(err.value.__cause__, httpx.InvalidURL)
    assert recorder.requests == []


def test_failure_log_counts_hops() -> None:
    with capture_logs() as logs, pytest.raises(GuardError):
        _fails(
            "https://example.com/start",
            lambda _: _redirect("http://169.254.169.254/"),
        )
    assert logs[-1]["event"] == "Fetching page failed."
    assert logs[-1]["hops"] == 2
