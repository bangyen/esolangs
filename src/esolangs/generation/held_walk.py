"""Brainfuck that reads every input first, then walks a state machine over them.

:mod:`esolangs.generation.tape_walk` reads as it walks, so a machine must take
the inputs in order, and two numbers in halves cost it a state a value of the
first.  Held on the tape, the halves lie in step and four states find a shared
bit: n=12 brainfuck 1,154 -> 191 chars.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from functools import partial

from esolangs.generation.machine import STATES, Machine, machine, numberings
from esolangs.generation.projection import essential_inputs, named_orders, read_at
from esolangs.generation.tape_walk import _filled, _go, _rungs, cancelled

_MIRROR = str.maketrans("<>", "><")


def held_walks(
    table: str,
    n: int,
    *,
    states: int = STATES,
    flat: bool = False,
    walk: Callable[[Machine], str] | None = None,
) -> Iterator[list[str]]:
    """Yield walks of ``table`` in each named order but the one it is read in.

    An order's walks differ in how the states are numbered.

    An input's byte takes every second cell, the state the cell before it.  Each
    program starts and ends its reads and its walk on such a cell, and adds the
    answer to a zero cell with only zeros past it, where the pointer ends.
    ``flat`` writes the step once an input and nests no loop but the rungs, all
    of whose closers see zero.  ``walk`` draws the walk from the first byte
    rightward instead, and may end anywhere.
    """
    used = essential_inputs(table, n)
    if len(used) < 2:
        return
    _, step, back, step_back = named_orders(used)
    # A walk from the end starts where the reads stop, on a mirrored tape.
    walks = [(step, False), (back, True), (step_back, True)]
    for order, mirrored in walks:
        if mirrored and order == step:
            continue
        found = machine(read_at(table, order, n), states)
        if found is None:
            continue
        cells = order[::-1] if mirrored else order
        reads = _reads({at: 2 * cell for cell, at in enumerate(cells)}, n)
        if mirrored:
            # An odd input has no pair and lies past the last one read.
            reads += _go(2 * cells.index(max(cells)), 2 * len(cells) - 2)
        else:
            # Every byte is nonzero and the cell left of the first is not.
            reads += "[<<]>>"
        draw = walk or partial(_walk, passes=len(used), flat=flat)
        texts = [*map(draw, numberings(found))]
        if mirrored:
            texts = [text.translate(_MIRROR) for text in texts]
        yield [cancelled(reads + text) for text in texts]


def _reads(cells: dict[int, int], n: int) -> str:
    """Read each input into its cell, an ignored one where the next will go."""
    text = []
    at, last = 0, max(cells)
    for place in range(last + 1):
        to = cells[next(i for i in range(place, last + 1) if i in cells)]
        # The first half's bytes lie four apart, so a loop finds the first.
        far = to < at and at - to > 4
        text.append(f"[<<<<]{_go(-4, to)}" if far else _go(at, to))
        text.append(",")
        at = to
    if last + 1 < n:
        # Past the last byte: the walk's first state or its zeros, so cleared.
        text.append(">" + "," * (n - 1 - last) + "[-]<")
    return "".join(text)


def _walk(found: Machine, *, passes: int, flat: bool) -> str:
    """Walk rightward from the first byte, and stop on the answer."""
    states = len(found.answers)
    moves = _filled([*found.moves[0], *found.moves[1]])
    # The byte less "0", counted off in the next state's cell.
    step = ">++++++[<-------->-]<"
    # A read 1 picks the second row of moves; the next state lies past the byte.
    step += f"[<{'+' * states}>-]<{_rungs(moves, 0, 2, flat=flat)}>>>"
    body = step * passes if flat else f"[{step}]"
    start = "<" + "+" * found.start + ">" if found.start else ""
    return start + body + "<" + _rungs(_filled(found.answers), 0, 1, flat=flat) + ">"
