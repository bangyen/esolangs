"""Exact written workspace of generated 3x programs."""

from fractions import Fraction
from functools import cache

from esolangs.languages.three_x.generator import block_inputs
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


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Return R, the commands that block discards repeat.

    Popping ``p`` pairs repeats ``2p - 2``.  The first block of a guard pops
    with the bit and a 3, so ``p`` is half its entries plus one; a later one
    has lost an entry to the ``v`` before it.
    """
    loops = program.count("(v)")
    # Every walked input has a guard, and each looping input halves the blocks.
    entries = 1 << program.count("?(")
    return {"R": loops * (entries // (loops + 1) - 2) + 2 * loops.bit_length()}


def size_terms(n: int, _: str) -> dict[str, int]:
    """Return K, a pair lookup's characters beside its entries.

    Counts fall by one at most across ranks, so the costliest ranking is 00,
    10, 11, 01 at T/8 entries each, one more of the first and one fewer of
    the last: 3 characters under equal counts, and 50 of keys.
    """
    looped = block_inputs(n - 1) if n > 1 else 0
    stepped = n - 1 - looped
    discards = 9 * ((1 << looped) - 1) + 4 * looped
    steps = 11 * stepped - 2 + (1 << stepped) // 2
    return {"K": 28 + 47 + discards + steps + 10}
