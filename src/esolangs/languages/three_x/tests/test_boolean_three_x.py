"""three_x generator tests."""

from fractions import Fraction

import pytest

import esolangs
from esolangs.languages.three_x import generator as boolean
from esolangs.languages.three_x.generator import _codes, _constant, _walk
from esolangs.languages.three_x.interpreter import run
from esolangs.runtime.io import ScriptedIO
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_constant_output,
    evaluate_generated,
)
from tests.support.witness_tables import dense


def _grammar_level(length: int, memo: dict[int, dict[Fraction, str]]) -> dict:
    """Oracle: constants whose shortest ``3 | C C C x`` program is ``length`` long."""
    if length in memo:
        return memo[length]
    if length == 1:
        memo[1] = {Fraction(3): "3"}
        return memo[1]
    lower = {size: _grammar_level(size, memo) for size in range(1, length)}
    seen = set().union(*lower.values())
    fresh: dict[Fraction, str] = {}
    for first, divisors in lower.items():
        for second, subtracted in lower.items():
            tops = lower.get(length - 1 - first - second)
            if tops is None:
                continue
            for a, code_a in divisors.items():
                if a == 0:
                    continue
                for b, code_b in subtracted.items():
                    for c, code_c in tops.items():
                        value = (c - b) / a
                        if value not in seen and value not in fresh:
                            fresh[value] = code_a + code_b + code_c + "x"
    memo[length] = fresh
    return fresh


def _evaluate(code: str) -> Fraction:
    """Evaluate a ``C ::= 3 | C C C x`` program with exact rationals."""
    stack: list[Fraction] = []
    for char in code:
        if char == "3":
            stack.append(Fraction(3))
        else:
            c, b, a = stack.pop(), stack.pop(), stack.pop()
            stack.append((c - b) / a)
    (value,) = stack
    return value


class TestThreeX:
    def test_stack_lookup_reads_projected_inputs(self) -> None:
        for table in ("01", "0110", "0011", "00010111"):
            program = boolean.three_x(table)
            assert program.startswith("3333xv")
            assert program.count("?") == len(table).bit_length() - 1
            assert evaluate_generated("3x", table) == table

    def test_constant_table_has_no_override_blocks(self) -> None:
        """When every row equals the default, no ( ... ) guards are emitted."""
        _check_constants()
        assert "(" not in boolean.three_x("0" * 4)
        assert "(" not in boolean.three_x("1" * 4)
        assert boolean.three_x("0" * (2**7)).count("?") == 7

    def test_constants_are_distinct_grammar_programs(self) -> None:
        """Every key is a ``3 | C C C x`` program; no two share a value."""
        values = [_evaluate(_constant(k)) for k in range(3000)]
        assert len(set(values)) == len(values)  # a key has to be distinct

    def test_constant_lengths_are_closed_form(self) -> None:
        """Key ``k`` costs ``4 + 3 * (bit_length(k) - 1)`` characters; key 0 is 3."""
        assert _constant(0) == "3"
        for k in range(1, 3000):
            assert len(_constant(k)) == 4 + 3 * (k.bit_length() - 1)

    def test_constants_match_the_grammar_enumeration_lengths(self) -> None:
        """Against the shortest-first enumeration: equal for 16 keys, 3 longer by 41."""
        memo: dict[int, dict[Fraction, str]] = {}
        oracle: list[str] = []
        length = 0
        while len(oracle) < 41:
            length += 1
            oracle.extend(_grammar_level(length, memo).values())
        mine = [len(_constant(k)) for k in range(41)]
        assert mine[:16] == [len(c) for c in oracle[:16]]
        assert all(m <= len(c) + 3 for m, c in zip(mine, oracle[:41], strict=True))

    def test_constants_run_to_their_value(self) -> None:
        """The interpreter agrees with the exact evaluation for the first 40 keys."""
        for k in range(40):
            io = ScriptedIO("")
            run(_constant(k) + "!", io)
            assert Fraction(io.getvalue().strip()) == _evaluate(_constant(k))


def _check_constants() -> None:
    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                program = esolangs.generate("3x", bit * (1 << n), **options).source
                for row in ("0" * n, "1" * n):
                    io = ReadFirstIO(
                        esolangs.encode_inputs("3x", [int(b) for b in row]) + " 7",
                        expected=n,
                    )
                    assert_constant_output(run, program, io, bit, n)
                    assert io.input_num() == 7


@pytest.mark.parametrize("ignored", [(), (0,), (4,), (7,), (2, 7)])
def test_dense_tables_discard_by_weight(ignored: tuple[int, ...]) -> None:
    n = 8
    used = [i for i in range(n) if i not in ignored]
    core = dense(len(used))
    table = "".join(
        core[int("".join(f"{row:0{n}b}"[i] for i in used), 2)] for row in range(1 << n)
    )
    program = boolean.three_x(table)
    assert program.count("(") == len(used)
    for row in range(0, 1 << n, 5):
        io = ReadFirstIO(" ".join(f"{row:0{n}b}") + " 7", expected=n)
        run(program, io)
        assert (io.getvalue(), io.input_num()) == (table[row], 7)


def test_a_walk_keeps_every_key_apart() -> None:
    """A move's key is the bit less the state, over 3; an answer's is the state."""
    codes = [_evaluate(code) for code in _codes(24)]
    keys = [key for s in codes for key in (s, -s / 3, (1 - s) / 3)]
    assert len(set(keys)) == len(keys)
    for modulus in (3, 5, 7):
        table = "".join(str(int(row % modulus == 1)) for row in range(64))
        program = _walk(table, 6)
        assert program is not None
        for row, answer in enumerate(table):
            io = ScriptedIO(" ".join(f"{row:06b}"))
            run(program, io)
            assert io.getvalue() == answer
