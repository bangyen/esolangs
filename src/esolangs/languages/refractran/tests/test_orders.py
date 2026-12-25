"""REFRACTRAN's diagram tests the inputs in the best of four named orders."""

from collections.abc import Callable

import pytest

import esolangs

#: Rules of two halves a and b of six inputs, and their sizes.
_RULES: dict[str, tuple[Callable[[int, int], bool], int]] = {
    "a < b": (lambda a, b: a < b, 438),
    "a == b": (lambda a, b: a == b, 461),
    "carry": (lambda a, b: a + b >= 64, 438),
    "top sum bit": (lambda a, b: (a + b) >> 5 & 1 == 1, 479),
}


def _halves(rule: Callable[[int, int], bool], k: int) -> str:
    size = 1 << k
    return "".join("01"[rule(a, b)] for a in range(size) for b in range(size))


@pytest.mark.parametrize("name", _RULES)
def test_two_numbers_are_tested_in_step(name: str) -> None:
    rule, size = _RULES[name]
    table = _halves(rule, 6)
    artifact = esolangs.generate("REFRACTRAN", table)
    assert len(artifact.source) == size
    # 13 and 64 are coprime: every 13th row meets each b.
    for row in range(0, len(table), 13):
        bits = [row >> (11 - i) & 1 for i in range(12)]
        assert artifact.evaluate(bits).answer == table[row]
