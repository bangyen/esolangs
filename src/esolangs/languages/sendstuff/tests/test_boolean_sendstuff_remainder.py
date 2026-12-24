"""SendStuff's remainder and counting routes: every row, and what they refuse."""

from collections.abc import Callable

import pytest

import esolangs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.sendstuff._remainder import count_test, remainder_test
from esolangs.languages.sendstuff.interpreter import run
from esolangs.runtime.io import ScriptedIO

#: Rules of two halves a and b, and their sizes at n=12.
_RULES: dict[str, tuple[Callable[[int, int], bool], int]] = {
    "a < b": (lambda a, b: a < b, 82),
    "a > b": (lambda a, b: a > b, 69),
    "a == b": (lambda a, b: a == b, 84),
}


def _threshold(table: str) -> str | None:
    n = len(table).bit_length() - 1
    used = essential_inputs(table, n)
    return remainder_test(read_at(table, used, n), n, used)


def _counted(profile: str, n: int) -> str:
    """The table that answers ``profile`` at the count of ones modulo its length."""
    return "".join(profile[row.bit_count() % len(profile)] for row in range(1 << n))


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
    for modulus in (9, 101):
        remainders = [int(f"{row:b}") % modulus for row in range(16)]
        order = sorted(set(remainders))
        for start in range(len(order)):
            for width in range(1, len(order)):
                ones = {order[(start + i) % len(order)] for i in range(width)}
                table = "".join("01"[r in ones] for r in remainders)
                program = _threshold(table)
                # An inner input may be ignored, or no division fit the range.
                if program is None:
                    continue
                built += 1
                _answers(program, table)
                padded = "".join(bit * 2 for bit in table) * 2
                if width % 4 == 1 and (program := _threshold(padded)):
                    _answers(program, padded)
    assert built > 40


def test_two_ranges_are_refused() -> None:
    assert _threshold("0110100110010110") is None
    assert _threshold(_halves(lambda a, b: a < b or a == b + 2, 2)) is None


@pytest.mark.parametrize("n", [8, 11, 18])
def test_a_count_past_nine_inputs_is_told_by_its_period(n: int) -> None:
    """Parity, and the row's own number modulo 3, are one length at every n."""
    parity = _counted("01", n)
    thirds = "".join("10"[row % 3 > 0] for row in range(1 << n))
    for table, text in ((parity, "ModuloBy 20>"), (thirds, "ModuloBy 30>")):
        program = esolangs.generate("SendStuff", table).source
        assert "(ModuloBy 99>(Multiply 11>" in program
        assert text in program
        _check(table, max(1, len(table) // 256 | 1))


def test_ignored_ends_are_cut_off_a_count() -> None:
    table = "".join(bit * 4 for bit in _counted("01", 6)) * 2
    program = esolangs.generate("SendStuff", table).source
    assert "(DivideBy 100>(ModuloBy 1000000>(ModuloBy 99>" in program
    _answers(program, table)


def test_counting_refuses_what_no_period_tells() -> None:
    majority = "".join(str(int(row.bit_count() > 5)) for row in range(1 << 10))
    assert count_test(majority, 10, list(range(10))) is None
    # One input, and inputs that do not lie together.
    assert count_test("01", 3, [1]) is None
    assert count_test("0110", 3, [0, 2]) is None
