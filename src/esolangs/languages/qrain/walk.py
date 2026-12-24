"""Run a state machine over the inputs in one loop, a flag a state.

The loop ends on the read past the last input: ``,`` then does nothing, so
the read cell holds only the five bits ``+`` queues after it, and its fifth
bit is 0 where a byte's is 1.  The first byte keeps its seven-bit tail for
the answer.
"""

from __future__ import annotations

from esolangs.generation.helpers import move_text
from esolangs.generation.machine import machine

#: The split's flag, the read, a flag a bit, the kept first byte; state ``s``
#: and its landing are cells ``_STATES + 2s`` and one further.
_GUARD, _READ, _ONE, _ZERO, _FIRST, _ANSWER, _STATES = 0, 1, 2, 3, -1, 4, 5


class _Code:
    """Text that tracks the pointer."""

    def __init__(self) -> None:
        self.parts: list[str] = []
        self.at = _FIRST

    def on(self, cell: int, code: str) -> None:
        self.parts += [move_text(self.at, cell, ">", "<"), code]
        self.at = cell

    def split(self, cell: int) -> None:
        """Take ``cell``'s front bit, raising the flag it names."""
        for at, code in (
            (_GUARD, "+"),
            (cell, "[-"),
            (_GUARD, "-"),
            (_ONE, "+"),
            (cell, "]"),
            (_GUARD, "[-"),
            (cell, "-"),
            (_ZERO, "+"),
            (_GUARD, "]"),
        ):
            self.on(at, code)


def walked(table: str) -> str | None:
    """Return the loop for ``table``, or None where no machine answers it."""
    if (found := machine(table)) is None:
        return None
    out = _Code()
    out.on(_FIRST, ",")
    out.split(_FIRST)
    out.on(_STATES + 2 * found.start, "+")
    # Nine bits, as many as each pass leaves in the read cell.
    out.on(_READ, "+" * 9 + "[")
    landed: set[int] = set()
    for flag, moves in ((_ONE, found.moves[1]), (_ZERO, found.moves[0])):
        out.on(flag, "[-")
        for state, to in enumerate(moves):
            if to is None or to == state:
                continue
            landed.add(to)
            here = _STATES + 2 * state
            out.on(here, "[-")
            out.on(_STATES + 2 * to + 1, "+")
            out.on(here, "]")
        out.on(flag, "]")
    for state in sorted(landed):
        there = _STATES + 2 * state + 1
        out.on(there, "[-")
        out.on(there - 1, "+")
        out.on(there, "]")
    out.on(_READ, "-" * 9 + ",+++++")
    out.split(_READ)
    out.on(_READ, "---]")
    ones = [state for state, answer in enumerate(found.answers) if answer]
    zeros = [state for state, answer in enumerate(found.answers) if not answer]
    flipped = len(zeros) < len(ones)
    out.on(_ANSWER, "+" if flipped else "++-")
    for state in zeros if flipped else ones:
        here = _STATES + 2 * state
        out.on(here, "[-")
        out.on(_ANSWER, "+-")
        out.on(here, "]")
    out.on(_ANSWER, ".")
    out.on(_FIRST, ".")
    return "".join(out.parts).lstrip("<>")
