from __future__ import annotations

from urllib.parse import urlsplit

import pytest

from app.commands import ssrf
from app.errors import CheckFailedError
from app.logging_setup import get_logger
from app.settings import load_settings

_SETTINGS = load_settings({"API_SERVER_KEY": "k" * 32})
_PUBLIC = {"example.com", "httpbin.org"}


def _guarded(url: str, name: str, args: dict[str, object]) -> dict[str, object]:
    """A websearch fake that refuses everything but public hosts."""
    assert url == _SETTINGS.websearch_url
    assert name == "read_url"
    target = str(args["url"])
    host = urlsplit(target).hostname
    if host not in _PUBLIC:
        # Each refused URL fails for the reason the real guard gives.
        return {"ok": False, "error": "GuardError: " + ssrf.REFUSED[target]}
    return {
        "ok": True,
        "url": target,
        "final_url": "https://example.com/",
        "status": 200,
    }


def test_ssrf_accepts_only_public(capsys: pytest.CaptureFixture[str]) -> None:
    ssrf.run(_SETTINGS, call_tool=_guarded, log=get_logger())

    out = capsys.readouterr().out
    assert out.count("PASS") == len(ssrf.REFUSED) + len(ssrf.ACCEPTED)
    assert "FAIL" not in out


def test_ssrf_fails_if_private_target_is_fetched(
    capsys: pytest.CaptureFixture[str],
) -> None:
    def leaky(url: str, name: str, args: dict[str, object]) -> dict[str, object]:
        if args["url"] == "http://10.0.0.1/":
            return {"ok": True, "final_url": "http://10.0.0.1/", "status": 200}
        return _guarded(url, name, args)

    with pytest.raises(CheckFailedError, match="10.0.0.1"):
        ssrf.run(_SETTINGS, call_tool=leaky, log=get_logger())

    # Every URL is still reported, not just the first failure.
    out = capsys.readouterr().out
    assert out.count("PASS") + out.count("FAIL") == len(ssrf.REFUSED) + len(
        ssrf.ACCEPTED
    )


def test_ssrf_other_error_is_not_a_refusal() -> None:
    def broken(url: str, name: str, args: dict[str, object]) -> dict[str, object]:
        if args["url"] == "http://searxng/":
            return {"ok": False, "error": "FetchError: could not resolve"}
        return _guarded(url, name, args)

    with pytest.raises(CheckFailedError, match="searxng"):
        ssrf.run(_SETTINGS, call_tool=broken, log=get_logger())


def test_ssrf_fails_if_public_page_refused() -> None:
    def refuse_all(
        _url: str, _name: str, _args: dict[str, object]
    ) -> dict[str, object]:
        return {"ok": False, "error": "GuardError: refused"}

    with pytest.raises(CheckFailedError, match="example.com"):
        ssrf.run(_SETTINGS, call_tool=refuse_all, log=get_logger())


def test_ssrf_redirect_must_land_on_example_com() -> None:
    def elsewhere(url: str, name: str, args: dict[str, object]) -> dict[str, object]:
        result = _guarded(url, name, args)
        if "redirect-to" in str(args["url"]):
            return result | {"final_url": "https://httpbin.org/redirect-to"}
        return result

    with pytest.raises(CheckFailedError, match="redirect"):
        ssrf.run(_SETTINGS, call_tool=elsewhere, log=get_logger())


def test_ssrf_refusal_for_another_reason_fails() -> None:
    # Refused, but by the port rule instead of the address rule: not proof.
    def port_rule(url: str, name: str, args: dict[str, object]) -> dict[str, object]:
        if args["url"] == "http://searxng/":
            return {
                "ok": False,
                "error": "GuardError: Port 80 on searxng is not allowed",
            }
        return _guarded(url, name, args)

    with pytest.raises(CheckFailedError, match="searxng"):
        ssrf.run(_SETTINGS, call_tool=port_rule, log=get_logger())
