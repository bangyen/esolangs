"""Programs for docs/proofs/weaker-classes.md#cod, drawn cell by cell."""

from __future__ import annotations

import itertools
from collections.abc import Sequence

from esolangs.languages.cod.interpreter import _Image, _land, _State

type Cells = dict[tuple[int, int], str]
#: For each state, the state to go to on a 0 and on a 1, and whether a 2 halts.
type Automaton = list[tuple[int, int, bool]]


def draw(cells: Cells) -> str:
    """Return the program whose cells not given are waves."""
    high, wide = (max(at[axis] for at in cells) + 1 for axis in (0, 1))
    return "\n".join(
        "".join(cells.get((row, col), "~") for col in range(wide))
        for row in range(high + 1)
    )


def down(cells: Cells, row: int, col: int, code: str) -> None:
    cells |= {(row + k, col): char for k, char in enumerate(code)}


def right(cells: Cells, row: int, col: int, code: str) -> None:
    cells |= {(row, col + k): char for k, char in enumerate(code)}


def shuttle(cells: Cells, top: int, left: int, code: str, depth: int) -> None:
    """Draw a U that a cod enters at the top left and leaves at the top right.

    ``code`` lies between its two ``_``, so a cod runs it forward and backward by
    turns until it has a 0 at one of them, each way in ``2 * depth + 2`` ticks.
    """
    path = [(top + 2 + k, left) for k in range(depth)]
    path += [(top + 1 + depth, left + 1)]
    path += [(top + 1 + depth - k, left + 2) for k in range(depth)]
    assert len(code) <= len(path)
    cells |= dict(zip(path, code.ljust(len(path)), strict=True))
    cells |= {(top, left): " ", (top, left + 2): " "}
    cells |= {(top + 1, left): "_", (top + 1, left + 2): "_"}


def classify(small: str, cycle: str) -> str:
    """Return a program that reads ``v >= 0`` and prints ``(small + cycle * ...)[v]``.

    Both are strings of the digits 0 and 1, and every cod dies.
    """
    first, half = len(small), len(cycle)
    arms: list[tuple[str, str, str]] = [
        # Past the kills v - k >= 0 is left.  Only a 0 gets out: 2, 4, ... die at
        # the second "<" on a way back, and 1, 3, ... at the first.
        ("<(" * k + ")", "<)<((", digit)
        for k, digit in enumerate(small)
    ]
    for rest in range(2 * half):
        # Out iff the value is an odd multiple of ``half``; any other 0 dies.
        start = (half if rest < half else 3 * half) - rest
        code = "<(" * first + ")" * start
        arms.append((code, "<(" * half, cycle[rest % half]))
    depth = max(len(code) for _, code, _ in arms)
    above = max(len(code) for code, _, _ in arms) + 3
    cells: Cells = {(2, 1): ">"}
    down(cells, 0, 2, "...")
    wide = 4 * len(arms) + 8
    for i, (before, code, digit) in enumerate(reversed(arms)):
        # From the right, each one's way out passes below those before it.
        left, top = 4 * (len(arms) - i), above + i * (depth + 3)
        right(cells, 2, left - 1, " +" if i else "  ")
        if i:
            right(cells, 2, left + 1, "  ")
        down(cells, 3, left, before.ljust(top - 3))
        shuttle(cells, top, left, code, depth)
        out = ")" * int(digit) + "---"
        right(cells, top, left + 3, out.rjust(wide - left - 3))
    return draw(cells)


def compare(one: int, other: int, more: int) -> str:
    """Return a program that prints 12 if ``one * x <= other * y + more``, else 21.

    Each number has an arm for even and one for odd values, which takes 1 off in
    ``unit * one`` or ``unit * other`` ticks.  The factors are 1 or more.  ``x`` and its
    print are on the left and ``y`` on the right, so no two cods meet.
    """
    unit, wide = 8, 12
    # How many ticks later than those of ``x`` the arms of ``y`` begin.
    late = unit * (2 * one - 2 * other + more) + unit // 2
    cells: Cells = {}
    for nth, factor, wait in ((0, one, max(-late, 0)), (1, other, max(late, 0))):
        trip = unit * factor
        half: Cells = {(2, 1): ">"}
        down(half, 0, 2, "...")
        right(half, 2, 3, " +    ")
        for left, start, top in ((4, ")", 6 + wait + trip), (8, "))", 6 + wait)):
            down(half, 3, left, start.ljust(top - 3))
            shuttle(half, top, left, "<(", trip // 2 - 1)
            out = ")" * (nth + 1) + "---"
            right(half, top, left + 3, out.rjust(wide + 4 - left))
        edge = max(col for _, col in half)
        for (row, col), char in half.items():
            cells[row, edge + 2 + col if nth else edge - col] = char
    return draw(cells)


def total(low: int = 46) -> str:
    """Return a program that compares an even ``x`` with odd ``y`` and ``z``.

    One cod counts ``x``, ``y`` and ``z`` off in turn, reading each when it is
    done with the one before, and prints 2.  Two copies of ``x`` take twice as long
    over it and print 1.  With their ways out ``low`` rows down, one does so just before
    the first cod if ``x = y + z``, and one just after.
    """
    cells: Cells = {(2, 1): ">"}
    down(cells, 0, 2, "...")
    right(cells, 2, 3, " +   +   ) ")
    depth, slow = 8, 17
    wide = 13 + 3 * 5 + 5
    for left, top in ((4, low + slow + 3), (8, low)):
        down(cells, 3, left, "(".ljust(top - 3))
        shuttle(cells, top, left, "<(", slow)
        right(cells, top, left + 3, ")---".rjust(wide - left - 3))
    for k in range(3):
        left = 13 + 5 * k
        shuttle(cells, 2, left, "<(", depth)
        if k < 2:
            down(cells, 0, left + 3, "...")
            right(cells, 2, left + 4, " ")
    right(cells, 2, 13 + 10 + 3, "))---".rjust(wide - 26))
    return draw(cells)


def gap(low: int = 14) -> str:
    """Return a program that reads odd ``x``, ``y`` and ``z`` and any ``w``.

    Cods count ``x`` off on the left and ``y`` on the right.  At each end a copy
    prints 1 on the left or 3 on the right, and another reads on: the first to
    get there gets ``z`` and the other ``w``.  Each then counts its number off
    and prints 2 or 4, an even ``w`` nothing.  So ``z < |x - y|`` iff the first of
    1 and 3 is followed by its own side's second print before the other side's
    first.  ``low`` is
    the row of the ways that print 1 and 3.
    """
    depth, wide = 8, 22
    cells: Cells = {}
    for nth in (0, 1):
        half: Cells = {(2, 1): ">"}
        down(half, 0, 2, "...")
        right(half, 2, 3, " ")
        shuttle(half, 2, 4, "<(", depth)
        right(half, 2, 7, " +")
        down(half, 0, 9, "...")
        right(half, 2, 10, " ")
        shuttle(half, 2, 11, "<(", depth)
        right(half, 2, 14, (")" * (2 * nth + 2) + "---").rjust(wide - 13))
        down(half, 3, 8, " " * (low - 3))
        right(half, low, 8, (")" * (2 * nth + 1) + "---").rjust(wide - 7))
        edge = max(col for _, col in half)
        for (row, col), char in half.items():
            cells[row, edge + 2 + col if nth else edge - col] = char
    return draw(cells)


def _mirrored(cells: Cells, top: int, right: int, code: str, depth: int) -> None:
    """Draw ``shuttle`` mirrored: a cod enters at the top right, leaves at the left."""
    part: Cells = {}
    shuttle(part, top, 0, code, depth)
    cells |= {(row, right - col): char for (row, col), char in part.items()}


def _path(cells: Cells, corners: Sequence[tuple[int, int]]) -> None:
    """Open the cells along straight lines through ``corners``."""
    for start, end in itertools.pairwise(corners):
        at = start
        step = [(e > s) - (e < s) for s, e in zip(start, end, strict=True)]
        while at != end:
            cells[at] = " "
            at = (at[0] + step[0], at[1] + step[1])
        cells[end] = " "


def parity(short: int = 0) -> str:
    """Return a program that reads ``x >= 4`` and odd ``y`` and ``z``.

    For an even ``x`` it prints 43 if ``y >= x + z`` and 34 if not, and for an odd one
    21 if ``x > y + z`` and 12 if not.  Each lane lets through one parity of ``x``.
    For an odd ``x`` one cod counts ``x``, ``y`` and ``z`` off in turn along the top,
    reading each when it is done with the one before, and prints 2; a copy takes
    twice as long over ``x`` and prints 1.  For an even ``x`` one copy counts ``x``
    off, reads ``y`` at the bottom and prints 3 after it; another takes twice as
    long over ``x``, then reads ``z`` and prints 4 after it.  ``short`` takes that
    many ticks off the way of the copy that reads ``y``.
    """
    unit, slow, wide, bottom = 8, 17, 38, 80
    cells: Cells = {(2, 1): ">"}
    down(cells, 0, 2, "...")
    right(cells, 2, 3, " +   +   +))))")
    for k, left in enumerate((17, 22, 27)):
        shuttle(cells, 2, left, "<(", unit)
        if k < 2:
            down(cells, 0, left + 3, "...")
            right(cells, 2, left + 4, " ")
    right(cells, 2, 30, "))---".rjust(wide - 30))
    down(cells, 3, 12, "))".ljust(10))
    shuttle(cells, 13, 12, "<(", slow)
    right(cells, 13, 15, ")---".rjust(wide - 15))
    # The copies for an even ``x`` read at the bottom: the others' ways out pass above.
    down(cells, 3, 8, ")".ljust(30))
    shuttle(cells, 33, 8, "<(", unit)
    turn = 40 + short
    _path(cells, [(33, 11), (33, 14), (bottom, 14), (bottom, 18), (turn, 18)])
    _path(cells, [(turn, 18), (turn, 20), (turn + 1, 20)])
    shuttle(cells, turn + 2, 20, "<(", unit)
    _path(cells, [(turn + 1, 22), (turn, 22)])
    right(cells, turn, 23, ")))---".rjust(wide - 23))
    down(cells, 3, 4, ")".ljust(41))
    shuttle(cells, 44, 4, "<(", slow)
    _path(cells, [(44, 7), (44, 12), (bottom, 12), (bottom, 8), (64, 8), (64, 6)])
    _path(cells, [(64, 6), (69, 6)])
    _mirrored(cells, 70, 6, "<(", unit)
    down(cells, 64, 4, " )))) ")
    right(cells, 64, 0, "--- ")
    for col in (10, 16):
        down(cells, bottom, col, "...")
    return "\n".join(
        "".join(cells.get((row, col), "~") for col in range(wide))
        for row in range(bottom + 3)
    )


def automaton(states: Automaton) -> str:
    """Return a program that reads bits and a 2 and halts iff the states accept.

    One wire runs past every state's read and back to its start.  A cod going to
    state ``s`` joins it with the value ``s + n + 2``, has ``s + 1`` after a round
    and is dead after the next.
    """
    count = len(states)
    lap, most = count + 1, 2 * count + 2
    # Upward, every value the wire carries dies; downward, "(" comes after "<".
    valve = "<(" * most
    exits = 2 * most + 4
    wide = 8 + exits + count * (3 * exits + 6)
    # A cod is gone from the wire before the next one joins it.
    high = wide + 4 * most + 12
    cells: Cells = {}
    end = wide - 2
    right(cells, high, 2, " " * (end - 1))

    def join(col: int, top: int, value: int, to: int) -> None:
        """Lead a cod with ``value`` at ``top`` down to the wire as state ``to``."""
        goal = to + 1 + lap
        code = ")" * (goal + most - value)
        down(cells, top, col, code.ljust(high - top - len(valve)) + valve)
        # The copy that starts back along the wire dies at this "<".
        right(cells, high, col - 2 * goal - 1, ")" * goal + "<" + "(" * goal + "+")

    def leave(col: int, state: int) -> None:
        """Let state ``state`` off the wire and up to its read."""
        keep = "".join(
            ("<" if k != state + 1 else " ") + "(" for k in range(most, 0, -1)
        )
        down(cells, 2, col, keep.rjust(high - 2))
        cells[high, col] = "+"

    col = 3 + exits
    down(cells, 3, col, ">")
    join(col, 4, 0, 0)
    for state, (zero, one, accepts) in enumerate(states):
        col += 4
        leave(col, state)
        down(cells, 0, col + 1, "...")
        right(cells, 2, col + 2, " " * (3 * exits - 1))
        for token, kills in enumerate((" (<(<", "<( (<", "<(<( ")):
            arm = col + (token + 1) * exits
            cells[2, arm] = "+" if token < 2 else " "
            down(cells, 3, arm, kills)
            if token < 2:
                join(arm, 8, token - 2, (zero, one)[token])
            else:
                # Rejected, the cod goes up and down below the "_" forever.
                down(cells, 8, arm, "-" if accepts else ")_ ")
        col += 3 * exits
    assert col < end
    down(cells, high, end, "   ")
    down(cells, high, 2, "   ")
    right(cells, high + 2, 3, ("(" + "<(" * count).rjust(end - 3))
    cells |= {(0, wide - 1): "~"}
    return draw(cells)


def accepts(states: Automaton, tokens: Sequence[int]) -> bool:
    """Return whether the states accept the bits before the 2."""
    at = 0
    for token in tokens:
        at = states[at][token]
    return states[at][2]


def echo() -> str:
    """Return a program that prints the three numbers it reads, with -1 between."""
    wide = 40
    cells: Cells = {}
    for col, start in ((8, 9), (14, 13), (20, 19)):
        down(cells, 0, col, "...")
        cells[2, start] = ">"
    right(cells, 2, 0, "---".ljust(8))
    down(cells, 2, 15, " " * 5)
    for row, col, code in ((2, 21, ""), (6, 15, ""), (8, 25, ">("), (10, 14, ">(")):
        right(cells, row, col, code + "---".rjust(wide - col - len(code)))
    return draw(cells)


def shed(*, again: bool) -> str:
    """Return a program that sheds a copy each time its loop passes a ``+``.

    The copy prints, or goes into a second loop.
    """
    wide = 21
    cells: Cells = {(2, 1): ">"}
    down(cells, 0, 2, "...")
    right(cells, 2, 3, "  ")
    down(cells, 3, 4, ")  ")
    shuttle(cells, 6, 4, "<(", 8)
    cells[10, 6] = "+"
    row, col = (12, 12) if again else (10, 7)
    if again:
        right(cells, 10, 7, "   ")
        down(cells, 11, 9, " ")
        shuttle(cells, 12, 9, "(<", 6)
    for top, left in ((6, 7), (row, col)):
        right(cells, top, left, "---".rjust(wide - left))
    return draw(cells)


def readers(state: _State, image: _Image) -> int:
    """How many cods land on a read dot this tick."""
    return sum(_land(image, cod)[2] == "read" for cod in state)
