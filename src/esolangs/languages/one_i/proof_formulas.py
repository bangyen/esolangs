"""Longest runs, and the stack of a straight-line program, row by row.

A program with no ``?`` keeps no function, so its stack holds numbers only
and rows that reach the same stack at a read run alike from there.  The
shared route (:func:`~esolangs.languages.one_i.generator._shared`) holds one
index a read, so walking those stacks
(:func:`~esolangs.generation.reachable.worst_run`) prices every row.
"""

from typing import cast

from esolangs.generation.reachable import worst_run
from esolangs.languages.one_i.interpreter import _Machine
from esolangs.languages.one_i.words import suffix_bits
from esolangs.runtime.io import ScriptedIO

#: Only a word lookup's reader holds this: a loop's body after the print's.
_LOOP = "))[(("


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Return E, the longest run.

    A tree takes four steps a branch level and twelve in an arithmetic tail.
    A program with no ``?`` (the count, constants, short tails and the
    shared route) invokes nothing and takes L.
    """
    if "?" not in program:
        return {"E": len(program)}
    return {"E": _word_steps(program) if _LOOP in program else 4 * n + 4}


def _word_steps(program: str) -> int:
    """Price the longest way to a word, then its last digit's 2^(k-1) - 1 loops."""
    split = program.index(")")  # No word or fork holds one.
    frames: list[list[int]] = [[0, 0]]  # Steps so far, and the longer pushed arm.
    for command in program[:split]:
        if command == "[":
            frames.append([0, 0])
        elif command == "]":
            steps, _ = frames.pop()
            frames[-1] = [frames[-1][0] + 1, max(frames[-1][1], steps)]
        else:
            frames[-1][0] += 1
            if command == "?":
                frames[-1] = [sum(frames[-1]), 0]
    reader = program[split:]
    head, answer, rest = reader.split("[")
    loop, start = rest.split("]")
    digits = 1 << head.count(":*")
    return (
        frames[0][0]
        + len(head)
        + 2
        + len(start)
        + (digits - 1) * len(loop)
        + len(answer)
        - 1
    )


def size_terms(n: int, _: str) -> dict[str, int]:
    """Return K, the suffix bits that pick a row of a word, and B, the words."""
    k = suffix_bits(n)
    return {"B": 1 << (n - k), "K": k}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: a straight-line program's most bits over every row, or a word lookup's bound.

    ``one-i-v2`` counts each number's numerator and denominator (sign bits
    on negatives); the one frame peaks at bl(L) + 2 for its offset and
    command count, and the cursor at bl(2n-1) past the last digit read.
    """
    if _LOOP in program:
        return {"W": _word_bits(n, program)}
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


def _word_bits(n: int, program: str) -> int:
    """Bound a word lookup's state, which peaks in the loop.

    Two copies of x, below 2 over 2^H, take 2H + 4 bits each, the index
    k + 2 and the units of the comparison 9.  Both functions of every fork
    and of the loop stay on the stack, 16 bits and an offset each.  A fork's
    frame lies in the outermost one.
    """
    k = suffix_bits(n)
    width = len(program).bit_length()
    stack = (2 << k) + k + 19 + 2 * (n - k + 1) * (16 + width)
    return stack + 3 * width + 1 + (2 * n - 1).bit_length()


def _bits(value: int) -> int:
    return (value.bit_length() or 1) + (value < 0)


def _stack_bits(machine: _Machine) -> int:
    total = 0
    for value in machine.values:
        assert isinstance(value, tuple), "a straight-line stack holds exact numbers"
        for part in value:
            total += _bits(part.numerator) + _bits(part.denominator)
    return total
