"""Walk a state machine over the inputs, one labelled block a state.

The deque holds a token an input.  A block answers once none is left, else
drops one, reads an input and jumps to the next state's block::

    :<s>%<answer><Y?X?X~X<next on 1>#<next on 0>

A block standing before its next state on 0 falls into it.  An ignored
input's token is 1, and ``~Y<s>`` after the read has it repeat the block; where
only the first inputs are ignored, plain reads go before the walk instead.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.generation.machine import Machine, machine


def walked(table: str, essential: Sequence[int], arity: int) -> str | None:
    """Return the walk of ``table`` over its essential inputs, if one is found."""
    if (found := machine(table)) is None:
        return None
    first = min(essential)
    marks = "".join(str(int(i not in essential)) for i in range(first, arity))
    return "?X?X" * first + f"*{marks}" + _blocks(found, marked="1" in marks)


def _blocks(found: Machine, *, marked: bool) -> str:
    """Return the states' blocks and the two answers' ends."""
    # A move no row makes goes with the other one.
    pairs = [*zip(*found.moves, strict=True)]
    zeros = [one if zero is None else zero for zero, one in pairs]
    ones = [zero if one is None else one for zero, one in pairs]
    code = ""
    left = set(range(len(found.answers)))
    state: int | None = found.start
    while left:
        if state not in left:
            # One that no block left could fall into, where there is one.
            state = min(left, key=lambda s: (s in {zeros[t] for t in left - {s}}, s))
        left.remove(state)
        zero, one = zeros[state], ones[state]
        name = _name(state)
        code += f":{name}%{int(bool(found.answers[state]))}"
        if zero is None or one is None:
            # Every essential input is read: only ignored ones can be left.
            code += f"<Y?X?X#{name}" if marked else ""
            continue
        code += "<Y?X?X" + (f"~Y{name}" if marked else "")
        code += f"~X{_name(one)}" if one != zero else ""
        code += "" if zero in left else f"#{_name(zero)}"
        state = zero
    code += ":0!30@:1!31@"
    for name in map(_name, range(len(found.answers))):
        # A block only fallen into needs no label.
        if not any(f"{jump}{name}" in code for jump in ("~X", "~Y", "#")):
            code = code.replace(f":{name}%", "%")
    return code


def _name(state: int) -> str:
    return f"{state + 2:X}"
