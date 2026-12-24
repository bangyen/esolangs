"""Taglate walk: a table a level in the queue, read by one loop.

With L the distinct subtables of the widest level, the seed holds 2L cells a
level, each level behind a cell of 1, then a 0 and the root's state.  Cell
``2s`` is where subtable ``s`` goes on a 1 and ``2s + 1`` where it goes on a
0; subtable ``c`` is the character of code ``49 + 2c``, so less the input's
digit it is the number of cells to drop (``b``).  A turn of the loop reads an
input behind the state, subtracts, passes the level's cells and makes the 1
behind them 0 (``j``).  Then each count drops a cell and laps the queue, which
holds two zeros: that one and the seed's.  The next cell is the new state, and
the level's others go.  The last level's cells are the answers.

Two numbers' bits come in step from inputs read first, each to the front of its
level: a lap of the queue for the first half's levels and one for the second's.

Size:
    ``n(2L + 1) + 2L + 49`` characters, ``8L + 18`` more for the halves in step,
    and O(n^2 L^2) commands.  L is at most
    39, so every cell is printable and a narrow seed can be bootstrapped.
"""

from __future__ import annotations

from esolangs.generation.helpers import subtable_levels

#: Rotate past the next zero.
_PAST = "gyegze"
#: The most subtables a level whose cells stay below 127.
_WIDEST = (126 - 49) // 2 + 1


def walked_taglate(truth_table: str, *, halves: bool = False) -> str | None:
    """Return the walk, or None where a level is wider than 39 subtables.

    With ``halves``, the table's inputs are the halves of an even number in
    step, and are read a half at a time.
    """
    levels, answers = subtable_levels(truth_table)
    widest = max(map(len, levels))
    if widest > _WIDEST:
        return None
    seed = ""
    for depth, level in enumerate(levels):
        last = depth == len(levels) - 1
        for zero, one in level:
            for child in (one, zero):
                seed += str(answers[child]) if last else chr(49 + 2 * child)
        seed += "1" * (2 * (widest - len(level))) + "\1"
    read = "e" if halves else "h"
    level_loop = f"{read}{_PAST}b{'e' * 2 * widest}j{_PAST}gyjf{_PAST}{_PAST}gzfegyfgzf"
    lap = "e" * (2 * widest + 1)
    load = f"gyh{lap}{lap}gzeegye{lap}h{lap}gzee" if halves else ""
    return f"{seed}\0001\n{load}gy{level_loop}gzfi"
