"""Very logical esolang rewrite and workspace bounds from the generated source.

Execution: a row fires each source combinator atom at most once. A bound
subtree's two copies sit in the two halves of a ``?`` node, one of which the
row drops, so each source atom fires at most once; the ``L I (C C x)``
inside ``W`` copies the two ``C`` atoms beside ``x``, which sit on the spine
and fire, two more rewrites a ``W``. The row then fires one ``?`` per input
bit (one more for the trailing ``? I I`` in skip mode), one leaf bit, and the
halting step. With C/G/I/L the source atom counts, W the ``_W`` spellings,
and skip 1 for a trailing ``? I I``:

    E = (C + 2W) + G + (I - 1) + L + skip + (n + skip) + 2

attained on the parity table at every arity (n=8: 148 steps).

Workspace: a binding left inside a branch unfolds after that branch's read
and a lookup's ``W``-copied closures are forced after the last, so no
prefix of the run bounds it.  Every row is walked for the most live atoms P,
expression and frames peaked separately as WrittenState does.  Bits are
8P + 2*bl(n) + skip: 8 bits per live atom, the input counters reach bl(n)
bits each, and the trailing skip read sets input_ended (1 bit).
"""

from collections.abc import Callable
from functools import cache

from esolangs.generation.reachable import worst_run
from esolangs.languages.very_logical_esolang.generator import (
    _SKIP,
    _STEP,
    _W,
    _numeral,
    _unlambda,
)
from esolangs.languages.very_logical_esolang.interpreter import _Machine
from esolangs.runtime.combinators import stack
from esolangs.runtime.io import ScriptedIO

#: ``W`` as the generator spells it; a chance match only loosens the bound.
_W_TEXT = _unlambda(_W)
_SKIP_TEXT = _unlambda(_SKIP)


@cache
def _walk(n: int, program: str) -> tuple[int, int]:
    """Return the most steps and live atoms over every row.

    Each shared subterm is counted once per object, unfolded.
    """
    sizes: dict[int, tuple[object, int]] = {}

    def atoms(term: object) -> int:
        if isinstance(term, str):
            return 1
        if not isinstance(term, tuple):
            return 0
        hit = sizes.get(id(term))
        if hit is None or hit[0] is not term:
            hit = sizes[id(term)] = term, sum(atoms(item) for item in term)
        return hit[1]

    def expression(machine: _Machine) -> int:
        if machine.state is None:
            return 0
        head, args, _frame = machine.state
        return atoms(head) + sum(atoms(arg) for arg in stack((head, args))[1:])

    def frames(machine: _Machine) -> int:
        total = 0
        frame = None if machine.state is None else machine.state[2]
        while frame is not None:
            _outer, done, todo, frame = frame
            total += 1 + atoms(done) + atoms(todo)
        return total

    def most(measure: Callable[[_Machine], int]) -> tuple[int, int]:
        return worst_run(
            lambda bits: _Machine(program, ScriptedIO("".join(map(str, bits)))),
            lambda machine: machine.bits,
            measure,
            n,
        )

    steps, peak = most(expression)
    return steps, peak + most(frames)[1]


def size_terms(n: int, _program: str) -> dict[str, int]:
    """N: the lookup's numeral, the shorter of successors and binary."""
    return {"N": len(_numeral(n))}


def execution_terms(n: int, program: str) -> dict[str, int]:
    """E: each combinator atom once, two more rewrites a ``W``, then the walk.

    One ``?`` per input bit (plus one for a trailing ``? I I``), one leaf
    bit, and the halting step; the trailing ``I`` is the halting step, so
    only I - 1 of the source ``I`` atoms rewrite.
    """
    if _STEP in program:
        return {"E": _walk(n, program)[0]}
    src = program.replace("`", "")
    skip = 1 if program.endswith(_SKIP_TEXT) else 0
    combinators = (
        src.count("c")
        + 2 * program.count(_W_TEXT)
        + src.count("g")
        + (src.count("i") - 1)
        + src.count("l")
    )
    return {"E": combinators + skip + (n + skip) + 2}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """V: 8 bits per live atom at the worst row's peak, plus the input counters."""
    skip = 1 if program.endswith(_SKIP_TEXT) else 0
    return {"V": 8 * _walk(n, program)[1] + 2 * n.bit_length() + skip}
