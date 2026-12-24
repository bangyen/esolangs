"""REFRACTRAN's diagram tests the inputs in the best of four named orders."""

from collections.abc import Callable

import pytest

import esolangs

#: Rules of two halves a and b of six inputs, and their sizes.
_RULES: dict[str, tuple[Callable[[int, int], bool], int]] = {
    "a < b": (lambda a, b: a < b, 369),
    "a == b": (lambda a, b: a == b, 388),
    "carry": (lambda a, b: a + b >= 64, 369),
    "top sum bit": (lambda a, b: (a + b) >> 5 & 1 == 1, 407),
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


def test_ignored_inputs_keep_the_halves_in_step() -> None:
    """The halves are the essential inputs', whichever inputs those are."""
    inner = _halves(lambda a, b: a < b, 4)
    # Inputs 0, 4 and 10 of eleven are ignored.
    table = "".join(
        inner[(row >> 7 & 7) << 5 | row >> 1 & 31] for row in range(1 << 11)
    )
    artifact = esolangs.generate("REFRACTRAN", table)
    assert len(artifact.source) < 300
    for row in range(0, len(table), 7):
        bits = [row >> (10 - i) & 1 for i in range(11)]
        assert artifact.evaluate(bits).answer == table[row]
