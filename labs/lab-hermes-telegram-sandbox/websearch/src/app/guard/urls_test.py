import ipaddress
from collections.abc import Sequence

import pytest

from app.errors import GuardError
from app.guard.urls import check_resolved, parse_target, resolve_and_check


def _boom(host: str, port: int) -> Sequence[str]:
    raise AssertionError(f"resolver must not be called for {host}:{port}")


def _public(host: str, port: int) -> Sequence[str]:
    assert (host, port) == ("example.com", 443)
    return ["93.184.215.14"]


@pytest.mark.parametrize(
    "host", ["2852039166", "0x7f.1", "0177.0.0.1", "127.1", "0x7f000001"]
)
def test_integer_octal_hex_host_refused(host: str) -> None:
    with pytest.raises(GuardError):
        parse_target(f"http://{host}/")


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/",
        "file:///etc/passwd",
        "gopher://example.com/",
        "http://example.com:8080/",
        "https://example.com:22/",
        "http://user@example.com/",
        "http://user:pw@example.com/",
        "http:///path",
    ],
)
def test_scheme_port_userinfo_rules(url: str) -> None:
    with pytest.raises(GuardError):
        parse_target(url)


def test_default_and_explicit_ports_accepted() -> None:
    https = parse_target("https://Example.com:443/a/b?q=1#frag")
    assert (https.scheme, https.host, https.port, https.path_qs) == (
        "https",
        "example.com",
        443,
        "/a/b?q=1",
    )
    assert parse_target("http://example.com").port == 80
    assert parse_target("http://example.com").path_qs == "/"
    assert parse_target("http://example.com:80/x").port == 80


def test_trailing_dot_stripped() -> None:
    assert parse_target("https://example.com./").host == "example.com"


@pytest.mark.parametrize(
    "host",
    [
        "localhost",
        "LOCALHOST.",
        "app.localhost",
        "db.internal",
        "printer.local",
        "host.docker.internal",
        "metadata.google.internal",
    ],
)
def test_internal_names_refused(host: str) -> None:
    with pytest.raises(GuardError):
        parse_target(f"http://{host}/")


def test_ip_literals_parse() -> None:
    assert parse_target("http://93.184.215.14/").host == "93.184.215.14"
    assert parse_target("http://[2606:4700::1111]/").host == "2606:4700::1111"


def test_mixed_public_private_resolution_refused() -> None:
    with pytest.raises(GuardError) as err:
        check_resolved("example.com", ["93.184.215.14", "10.0.0.1"])
    assert "example.com" in str(err.value)
    assert "93.184.215.14" not in str(err.value)


def test_all_public_returns_first() -> None:
    assert check_resolved("example.com", ["93.184.215.14", "2606:4700::1111"]) == (
        ipaddress.ip_address("93.184.215.14")
    )


def test_empty_resolution_refused() -> None:
    with pytest.raises(GuardError):
        check_resolved("example.com", [])


def test_unparseable_address_refused() -> None:
    with pytest.raises(GuardError):
        check_resolved("example.com", ["not-an-ip"])


def test_literal_ip_skips_dns() -> None:
    target = parse_target("http://93.184.215.14/")
    assert resolve_and_check(target, _boom) == ipaddress.ip_address("93.184.215.14")


def test_literal_private_ip_refused() -> None:
    with pytest.raises(GuardError):
        resolve_and_check(parse_target("http://169.254.169.254/"), _boom)


def test_name_resolved_through_resolver() -> None:
    target = parse_target("https://example.com/")
    assert resolve_and_check(target, _public) == (ipaddress.ip_address("93.184.215.14"))
