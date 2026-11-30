"""Exact written workspace of generated 3x programs."""

from fractions import Fraction
from functools import cache

from esolangs.languages.three_x.interpreter import _advance, _prepare_source, _State


def _width(value: int) -> int:
    return max(1, value.bit_length()) + (value < 0)


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Keep the three data-component peaks together on each input path."""
    if program.startswith("?" * n + "["):
        return {"P": 2 * n}

    _, ends = _prepare_source(program)
    initial: _State = (0, (), (), ())
    pending = [(initial, (0, 0, 0))]
    maximum = 0

    @cache
    def fraction_bits(value: Fraction) -> int:
        return _width(value.numerator) + _width(value.denominator)

    inputs = Fraction(0), Fraction(1)
    while pending:
        state, (operands, returns, stored) = pending.pop()
        cursor, stack, jumps, variables = state
        peaks = (
            max(operands, sum(map(fraction_bits, stack))),
            max(returns, sum(map(_width, jumps))),
            max(stored, sum(fraction_bits(k) + fraction_bits(v) for k, v in variables)),
        )
        if cursor == len(program):
            maximum = max(maximum, sum(peaks))
            continue
        if program[cursor] == "?":
            pending.extend((_advance(state, program, value), peaks) for value in inputs)
        else:
            pending.append((_advance(state, program, target=ends.get(cursor)), peaks))
    return {"P": maximum}
