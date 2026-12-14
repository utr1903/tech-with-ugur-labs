"""Checks for the keys step."""

from __future__ import annotations

import pytest

from app.commands.invoke import Invoke
from app.generators.lcg import LcgKey
from app.generators.lfsr import LfsrKey
from app.keys.draw import KEY_NAMES
from app.keys.scenario import draw_scenario
from app.keys.store import load_draw, load_key, load_scenario, load_used, save_used
from app.logging_setup import Logger
from app.settings import Settings


def test_keys_command_stores_every_key_and_prints_no_key_value(
    settings: Settings,
    invoke: Invoke,
    silent_log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: seven keys are stored; the output has families and bit
    # sizes, and none of a key's digits or bytes.
    assert invoke(settings, "keys", "--seed", "4") == 0
    out = capsys.readouterr().out
    assert load_scenario(settings.keys_dir, log=silent_log) == draw_scenario(4)
    for name in KEY_NAMES:
        key = load_key(name, settings.keys_dir, log=silent_log)
        assert name in out
        for number in vars(key).values():
            # Small numbers (a length, a modulus of 2^32 is public) could
            # match by chance; every secret number here has 7+ digits.
            if isinstance(number, bytes):
                assert number.hex() not in out
            elif number > 10**6 and number != 2**32:
                assert str(number) not in out
    assert "96 bits" in out and "128 bits" in out and "256 bits" in out
    assert "254 bits" in out and "L = 127" in out
    lfsr = load_key("lfsr-wire", settings.keys_dir, log=silent_log)
    assert isinstance(lfsr, LfsrKey) and lfsr.length == 127
    secret = load_key("lcg-disk", settings.keys_dir, log=silent_log)
    assert isinstance(secret, LcgKey) and secret.modulus < 2**32


def test_keys_run_twice_resets_used_offsets_and_bumps_the_draw(
    settings: Settings, invoke: Invoke, silent_log: Logger
) -> None:
    # Property: every used offset goes back to 0 and the draw number rises.
    invoke(settings, "keys", "--seed", "2")
    save_used("lcg-wire", 500, settings.keys_dir, log=silent_log)
    assert load_draw(settings.keys_dir, log=silent_log) == 1
    invoke(settings, "keys", "--seed", "2")
    assert load_draw(settings.keys_dir, log=silent_log) == 2
    assert all(load_used(n, settings.keys_dir, log=silent_log) == 0 for n in KEY_NAMES)


def test_keys_output_is_the_same_for_one_seed_and_keys_differ(
    settings: Settings,
    invoke: Invoke,
    silent_log: Logger,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Property: fresh key numbers each run, yet the printed lines never vary.
    invoke(settings, "keys", "--seed", "2")
    first = capsys.readouterr().out
    key = load_key("lcg-wire", settings.keys_dir, log=silent_log)
    invoke(settings, "keys", "--seed", "2")
    assert capsys.readouterr().out == first
    assert load_key("lcg-wire", settings.keys_dir, log=silent_log) != key


@pytest.mark.parametrize("seed", ["0", "abc", "", "-1"])
def test_a_bad_seed_prints_one_reader_line_and_writes_nothing(
    settings: Settings,
    invoke: Invoke,
    capsys: pytest.CaptureFixture[str],
    seed: str,
) -> None:
    # Property: seed 0, text, nothing or a negative number fails with exit
    # code 1 and one line, no usage message, and leaves no key behind.
    assert invoke(settings, "keys", "--seed", seed) == 1
    assert capsys.readouterr().out == (
        "The command 'keys' failed: SEED must be a whole number of 1 or more, "
        f"such as SEED=1, not {seed!r}\n"
    )
    assert not settings.keys_dir.exists() or not any(settings.keys_dir.iterdir())
