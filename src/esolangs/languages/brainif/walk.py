"""BrainIf that walks a state machine with its line number as the state.

One cell a moved input, left of a cell holding 1; each state reads the cell
under the pointer, steps right and jumps, so a state costs about ten lines
whatever the inputs.  The 1 ends the walk, and the answer is printed from the
last '0' read, or a climbed one: n=12 two adjacent ones, 1,633 -> 753 chars.
"""

from __future__ import annotations

from esolangs.generation.machine import machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.brainif._assembly import _climb, _resolve

#: Reads one more byte into a cell already holding one.
_AGAIN = ["if 48 increment", "if 49 input"]


def walk(table: str, n: int) -> str | None:
    """Return the program, or None for a constant or past the state cap."""
    used = essential_inputs(table, n)
    if not used:
        return None
    # Leading ignored inputs are moves like any: a cell for them would sit
    # where the walk back looks for a '0'.
    passes = used[-1] + 1
    found = machine(read_at(table, list(range(passes)), n))
    if found is None:
        return None
    moves = found.moves

    lines = []
    lines += ["if 0 increment", "if 1 move left", *["if 0 move left"] * (passes - 1)]

    order, seen = [found.start], {found.start}
    for state in order:
        for half in (moves[1], moves[0]):
            to = half[state]
            if to is not None and to not in seen:
                seen.add(to)
                order.append(to)
    for at, state in enumerate(order):
        zero, one = moves[0][state], moves[1][state]
        zero, one = (one if zero is None else zero), (zero if one is None else one)
        after = order[at + 1] if at + 1 < len(order) else None
        lines.append(f"@s{state}")
        if (answer := found.answers[state]) is not None:
            lines.append(f"if 1 goto @a{int(answer)}")
        if zero is None:
            continue
        lines += ["if 0 input"]
        if zero != one:
            lines.append(f"if 49 goto @t{state}")
            lines += ["if 48 move right", f"if 0 goto @s{zero}", f"if 1 goto @s{zero}"]
            lines.append(f"@t{state}")
            lines.append("if 49 move right")
        else:
            lines += ["if 48 move right", "if 49 move right"]
        # The next block is fallen into: its cell is 0 or 1 like a jump's.
        if one != after:
            lines += [f"if 0 goto @s{one}", f"if 1 goto @s{one}"]

    tail = []
    if n > passes:
        # Read past the 1, on the cell to its right, and step back onto it.
        tail += ["if 1 move right", "if 0 input", *_AGAIN * (n - passes - 1)]
        tail += ["if 48 move left", "if 49 move left"]
    tail.append("if 1 move left")
    present = {answer for answer in found.answers if answer is not None}
    # Only when the all-ones row answers 0 may there be no '0' to find.
    climbs = table[-1] == "0"
    if True in present:
        lines += ["@a1", *tail, "if 48 increment", "if 49 output"]
        lines.append("if 49 goto @done")
    if False in present:
        back = ["if 49 move left"] * (passes if climbs else passes - 1)
        lines += ["@a0", *tail, *back, *(_climb() if climbs else []), "if 48 output"]
    lines.append("@done")
    return _resolve(lines)
