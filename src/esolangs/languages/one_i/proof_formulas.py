"""Straight-line programs run each command once; their stack, row by row.

A program with no ``?`` keeps no function, so its stack holds numbers only
and rows that reach the same stack at a read run alike from there.  The
shared route (:func:`~esolangs.languages.one_i.generator._shared`) holds one
index a read, so walking those stacks
(:func:`~esolangs.generation.reachable.worst_run`) prices every row.
"""

from typing import cast

from esolangs.generation.reachable import worst_run
from esolangs.languages.one_i.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Flag a program with no ``?``: nothing is invoked, so it takes L steps.

    The counted route is straight-line; so are constants, short tails and
    the shared route.
    """
    return {"F": int("?" not in program)}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: a straight-line program's most bits over every row, else zero.

    ``one-i-v2`` counts each number's numerator and denominator (sign bits
    on negatives); the one frame peaks at bl(L) + 2 for its offset and
    command count, and the cursor at bl(2n-1) past the last digit read.
    """
    if "?" in program or "[" in program:
        return {"W": 0}
    _, stack = worst_run(
        lambda bits: _Machine(program, ScriptedIO("".join(f"{b}\n" for b in bits))),
        lambda machine: cast(ScriptedIO, machine.io).reads,
        _stack_bits,
        n,
    )
    commands = sum(not char.isspace() for char in program)
    return {"W": stack + commands.bit_length() + 2 + (2 * n - 1).bit_length()}


def _bits(value: int) -> int:
    return (value.bit_length() or 1) + (value < 0)


def _stack_bits(machine: _Machine) -> int:
    total = 0
    for value in machine.values:
        assert isinstance(value, tuple), "a straight-line stack holds exact numbers"
        for part in value:
            total += _bits(part.numerator) + _bits(part.denominator)
    return total
