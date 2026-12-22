"""Exact command, character and bit bounds for the default dialect."""

from functools import cache

from esolangs.languages.slow_acv_mammalian.generator import _horner, _toggles

#: Exhaustive: the one-input maximum, below the Horner arm.
_ONE_INPUT_MAXIMUM = 8358


@cache
def _toggle_full(n: int) -> int:
    # DIGEST and SPRINT are both six letters, so the slot bits change nothing.
    return len(_toggles("0" * (1 << n), n, 255, list(range(n)), "after"))


@cache
def _horner_size(n: int) -> int:
    # Slot bits change nothing here either; every other arm is longer somewhere.
    program = _horner("0" * (1 << n), n, 255, "after")
    assert program is not None
    return len(program)


def source_size(n: int, _program: str) -> int:
    """The Horner arm at n=2..8, the all-essential toggle table from n=9."""
    if n == 1:
        return _ONE_INPUT_MAXIMUM
    return _horner_size(n) if n <= 8 else _toggle_full(n)
