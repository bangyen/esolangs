"""Walk a state machine over the inputs, one labelled block a state.

The deque holds a token an input.  A block answers once none is left, else
drops one, reads an input and jumps to the next state's block::

    :<s>%<answer><Y?X?X~X<next on 1>#<next on 0>
"""

from __future__ import annotations

from esolangs.generation.machine import machine

#: Read an input, ``0`` or ``1``, into X.
READ = "?X?X"


def walked(table: str) -> str | None:
    """Return the walk, or None past the states tried."""
    if (found := machine(table)) is None:
        return None
    states = sorted(range(len(found.answers)), key=lambda s: s != found.start)
    code = "*" + "0" * (len(table).bit_length() - 1)
    for state in states:
        code += f":{state + 2:X}%{int(bool(found.answers[state]))}"
        zero, one = (row[state] for row in found.moves)
        # A move no row makes goes with the other one.
        zero, one = (one if zero is None else zero), (zero if one is None else one)
        if zero is not None and one is not None:
            code += f"<Y{READ}~X{one + 2:X}#{zero + 2:X}"
    return code + ":0!30@:1!31@"
