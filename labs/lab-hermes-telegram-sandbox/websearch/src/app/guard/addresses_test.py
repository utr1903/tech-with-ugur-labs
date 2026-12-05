import ipaddress

import pytest

from app.guard.addresses import is_public


@pytest.mark.parametrize(
    "text",
    [
        "10.1.2.3",
        "172.16.0.1",
        "192.168.1.1",
        "127.0.0.1",
        "169.254.169.254",
        "100.64.0.1",
        "192.0.0.8",
        "198.18.0.1",
        "0.0.0.0",
        "224.0.0.1",
        "240.0.0.1",
        "::1",
        "::",
        "fc00::1",
        "fd00:ec2::254",
        "fe80::1",
        "ff02::1",
    ],
)
def test_private_ranges_refused(text: str) -> None:
    assert not is_public(ipaddress.ip_address(text))


@pytest.mark.parametrize("text", ["93.184.215.14", "2606:4700::1111"])
def test_public_accepted(text: str) -> None:
    assert is_public(ipaddress.ip_address(text))


@pytest.mark.parametrize("text", ["::ffff:169.254.169.254", "::ffff:10.0.0.1"])
def test_ipv4_mapped_v6_refused(text: str) -> None:
    assert not is_public(ipaddress.ip_address(text))


def test_ipv4_mapped_public_accepted() -> None:
    assert is_public(ipaddress.ip_address("::ffff:93.184.215.14"))


@pytest.mark.parametrize("text", ["64:ff9b::a00:1", "64:ff9b::a9fe:a9fe"])
def test_nat64_private_refused(text: str) -> None:
    assert not is_public(ipaddress.ip_address(text))


def test_nat64_public_accepted() -> None:
    assert is_public(ipaddress.ip_address("64:ff9b::5db8:d70e"))


def test_6to4_private_refused() -> None:
    assert not is_public(ipaddress.ip_address("2002:0a00:0001::1"))


def test_6to4_public_accepted() -> None:
    assert is_public(ipaddress.ip_address("2002:5db8:d70e::1"))


def test_teredo_refused() -> None:
    assert not is_public(ipaddress.ip_address("2001:0:4136:e378:8000:63bf:3fff:fdd2"))
