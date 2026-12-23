"""SendStuff's one-remainder route: sizes, every row, and what it refuses."""

from collections.abc import Callable

import pytest

import esolangs
from esolangs.generation.projection import essential_inputs
from esolangs.languages.sendstuff._threshold import threshold
from esolangs.languages.sendstuff.interpreter import run
from esolangs.runtime.io import ScriptedIO

#: Rules of two halves a and b, and their sizes at n=12.
_RULES: dict[str, tuple[Callable[[int, int], bool], int]] = {
    "a < b": (lambda a, b: a < b, 82),
    "a <= b": (lambda a, b: a <= b, 80),
    "a > b": (lambda a, b: a > b, 69),
    "a == b": (lambda a, b: a == b, 70),
    "a != b": (lambda a, b: a != b, 96),
    "a + b >= 64": (lambda a, b: a + b >= 64, 68),
}


def _halves(rule: Callable[[int, int], bool], k: int) -> str:
    size = 1 << k
    return "".join("01"[rule(a, b)] for a in range(size) for b in range(size))


def _check(table: str, step: int = 1) -> None:
    n = len(table).bit_length() - 1
    for options in ({}, {"balance": True}):
        artifact = esolangs.generate("SendStuff", table, **options)
        for row in range(0, len(table), step):
            bits = [row >> (n - 1 - j) & 1 for j in range(n)]
            assert artifact.evaluate(bits).answer == table[row]


@pytest.mark.parametrize("name", _RULES)
def test_halves_compare_by_one_remainder(name: str) -> None:
    rule, size = _RULES[name]
    table = _halves(rule, 6)
    assert len(esolangs.generate("SendStuff", table).source) == size
    # 13 and 64 are coprime: every 13th row meets each b, and 65 a = b.
    _check(table, 13)


def _answers(program: str, table: str) -> None:
    n = len(table).bit_length() - 1
    for row, answer in enumerate(table):
        io = ScriptedIO(f"{row:0{n}b}\n")
        run(program, io)
        assert io.getvalue() == answer


def test_every_range_of_every_modulus_answers() -> None:
    """Each circular range of remainders, plain and between ignored inputs."""
    built = 0
    for modulus in (9, 99, 101, 10**4):
        remainders = [int(f"{row:b}") % modulus for row in range(16)]
        order = sorted(set(remainders))
        for start in range(len(order)):
            for width in range(1, len(order)):
                ones = {order[(start + i) % len(order)] for i in range(width)}
                table = "".join("01"[r in ones] for r in remainders)
                program = threshold(table, 4)
                # A range may ignore an inner input, which leaves a gap.
                if program is None:
                    assert len(essential_inputs(table, 4)) < 4
                    continue
                built += 1
                _answers(program, table)
                padded = "".join(bit * 2 for bit in table) * 2
                if width % 4 == 1 and (program := threshold(padded, 6)):
                    _answers(program, padded)
    assert built > 300


def test_two_ranges_are_refused() -> None:
    assert threshold("0110100110010110", 4) is None
    assert threshold(_halves(lambda a, b: a < b or a == b + 2, 2), 4) is None
