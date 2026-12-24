"""Walk a state machine in one loop under ordinal pairing.

The loop's own ``[`` must be the last, so every other one is before it and every
other ``]`` in its body: ``[A[B[ C ]D]E]``.  A ``]`` on a nonzero cell then goes
back to its own part ahead of the loop, and the next ``[``, on the cell now zero,
comes back after the next ``]``.  That is a branch: ``]`` on ``s`` runs
``-A[-B[-C[``, as deep as ``s`` is high, and joins the body after the row of ``]``.

A pass takes two cells of tape, the state and then a byte, and goes on while the
byte is nonzero: an input read before the walk, or a mark that the read overwrites.
A 1 adds the states' count to the state, and each depth of the branch steps the
next pass's state to the move of the next.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.held_walk import held_walks
from esolangs.generation.machine import Machine, machine, numberings
from esolangs.generation.projection import essential_inputs, read_at

_MIRROR = str.maketrans("<>", "><")


def looped(table: str, n: int) -> list[str]:
    """Return walks of ``table`` that read as they go, and that read first."""
    programs = [text for texts in held_walks(table, n, walk=_walk) for text in texts]
    used = essential_inputs(table, n)
    span = [*range(used[0], used[-1] + 1)]
    found = machine(read_at(table, span, n))
    if found is not None:
        # The marks are laid rightward and walked back over, mirrored.
        marks = "," * used[0] + "+>>" * (len(span) - 1) + "+"
        last = "," * (n - 1 - used[-1])
        programs += [
            marks + _walk(form, ",", last).translate(_MIRROR)
            for form in numberings(found)
        ]
    return programs


def _walk(found: Machine, read: str = "", last: str = "") -> str:
    """Walk rightward from the first byte and print the answer.

    ``read`` opens a pass on its byte, and ``last`` runs once after them.
    """
    moves = [to or 0 for half in found.moves for to in half]
    answers = [int(bool(answer)) for answer in found.answers]
    # The way in is a pass left of the first, on an empty byte: past every branch,
    # but not past the step to the first move, which the start leaves out.
    start = f"<{_units(found.start - moves[0])}<"
    ahead = f"[-<{'+' * len(answers)}>[{_steps(moves, '>>', '<<')}[["
    body = f"{read}{'-' * 48}]]<>>{'+' * moves[0]}<<{']' * len(moves)}>>>]"
    # The last byte's cell is zero again, and the last state's once looked up.
    answer = f"<<{'+' * answers[0]}>{_steps(answers, '<', '>')}"
    answer += "]" * (len(answers) - 1)
    return f"{start}{ahead}{body}{last}{answer}++++++[<++++++++>-]<."


def _steps(values: Sequence[int], out: str, back: str) -> str:
    """Return a ``[`` an entry past the first, each stepping a cell to its value."""
    text = ""
    for before, value in pairwise(values):
        units = _units(value - before)
        text += f"[-{out}{units}{back}" if units else "[-"
    return text


def _units(amount: int) -> str:
    """Add ``amount`` without a loop, which would shift the pairing."""
    return ("+" if amount > 0 else "-") * abs(amount)
