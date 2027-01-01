"""three_x generator tests."""

import random
from fractions import Fraction

import pytest

from esolangs.languages.three_x.generator import (
    _NEG_HALF,
    _codes,
    _constant,
    _run_walk,
)
from esolangs.languages.three_x.interpreter import run
from esolangs.runtime.io import ScriptedIO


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
    def test_constants_run_to_their_value(self) -> None:
        """The interpreter agrees with the exact evaluation for the first 40 keys."""
        for k in range(40):
            io = ScriptedIO("")
            run(_constant(k) + "!", io)
            assert Fraction(io.getvalue().strip()) == _evaluate(_constant(k))

    def test_state_keys_never_meet(self) -> None:
        """A state's answer key and its two move keys are its own."""
        values = [_evaluate(code) for code in _codes(600)]
        keys = [key for s in values for key in (s, -s / 3, (1 - s) / 3)]
        assert len(set(keys)) == 1800

    def test_frozen_negative_half_is_negative_half(self) -> None:
        """The searched spelling of -1/2 that keys the run walk's Horner."""
        assert _evaluate(_NEG_HALF) == Fraction(-1, 2)

    @pytest.mark.slow
    def test_run_walk_answers_every_row(self) -> None:
        """Every row of run-walk programs at n<=8, sampled rows at n=10 and 12."""
        rng = random.Random(26)
        for n in (*range(2, 9), 10, 12):
            built = 0
            for _ in range(2):
                table = "".join(rng.choice("01") for _ in range(1 << n))
                program = _run_walk(table, n)
                if program is None:
                    continue
                built += 1
                assert _NEG_HALF in program
                rows = range(1 << n) if n <= 8 else rng.sample(range(1 << n), 8)
                for row in rows:
                    io = ScriptedIO(" ".join(f"{row:0{n}b}"))
                    run(program, io)
                    assert io.reads == n
                    assert io.getvalue().strip() == table[row], (n, row)
            # One of the two draws builds at every arity (2027-01-01): a route
            # that stopped building would otherwise check nothing.
            assert built, n
