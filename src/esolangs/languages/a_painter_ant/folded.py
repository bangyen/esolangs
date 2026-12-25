"""A Painter Ant folded scan: the table is read back and forth past one cell.

The first ``k`` inputs lift the ant to one of ``Y = 2^k`` levels, two rows
apart, and the others set its column among ``X``.  The program then walks every
ant through the table, two levels a pass, west and east in turn, so an ant on
level ``2j`` crosses the cell south of A on pass ``j``, and one on level ``2j+1``
the cell north of it, each at its own column's step.  A is the one white cell
there: after a step an ``N`` lifts the lower ant onto it if its row is a one, and
an ``S`` drops the upper ant, and that ant walks on a row off beside the rest.
Neither letter moves the other ant, and a row of a zero needs none.

Ants now rest on even rows, or on odd ones if they hopped.  Two white walls, a
cell a level each and one column apart, stop both kinds, and the last letters
put one kind on white and leave the other on black.  The next pass starts by
stepping both into one column and running south to a floor cell C, where the
first pass starts painting; each painted cell is entered by a pair such as
``nN``, which steps once whatever its colour, so a pass repaints the same cells.

Size:
    T/2 chars for the steps and one a row of a one; 5X + 15Y to set
    the index, paint and gather, near 17 sqrt T.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.generation.template import InputSlot, TemplateToken


def levels(essential: int) -> int:
    """The level inputs: a level costs 15 characters and a column 5."""
    return (essential - 1) // 2


def folded(
    weights: Sequence[int], table: str, slot: InputSlot
) -> list[TemplateToken] | None:
    """Lay the scan out, or None below five live inputs: the passes must be even."""
    u = sum(map(bool, weights))
    if u < 5:
        return None
    k = levels(u)
    rows, cols = 1 << k, 1 << (u - k)
    # Both kinds rest one column west of the walls' nearer one.  C lies west of
    # the walls.
    start = "sw" + "s" * (2 * rows - 1) + "sSPe" + "nNP" + "neEPnwWP" * rows
    out: list[TemplateToken] = [start + "n" + "e" * (cols + 1)]
    # Paint A, then go to the lane, a row north of the top level's scan row and
    # a column east of the scan, along P's row: no pass paints that.
    out.append("eEPs" + "e" * (cols + 1) + "n")
    rank = 0
    for weight in weights:
        if not weight:
            out += ["nNPs", slot, "sn"]
            continue
        if rank < k:
            # A one climbs onto the mark and on up; a zero is under it.
            out += ["nNPs", slot, "n" * (2 * (rows >> (rank + 1)) - 1)]
        else:
            # A one is held on the mark by the one beside it; a zero walks.
            step = cols >> (rank - k + 1)
            out += ["w"] * (rank == k)
            out += ["nNPwWPEs", slot, "w" * step + "sn"]
        rank += 1
    out.append("s")
    for level in range(0, rows, 2):
        east = level & 2
        lower, upper = (
            table[at * cols : (at + 1) * cols][:: -1 if east else 1]
            for at in (level, level + 1)
        )
        walk = "we"[east >> 1]
        out.append(
            "".join(
                walk + "N" * (low == "1") + "S" * (up == "1")
                for low, up in zip(lower, upper, strict=True)
            )
        )
        # One step more, so that no ant comes down onto A.
        out.append(walk + "ssss")
    out.append("w" * (2 * cols + 1) + "WnW")
    return out
