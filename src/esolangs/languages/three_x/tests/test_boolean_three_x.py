"""three_x generator tests."""

from fractions import Fraction

from esolangs.languages.three_x.generator import _constant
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
