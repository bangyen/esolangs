"""A Painter Ant folded scan: the table is read back and forth past one cell.

The first ``k`` inputs lift the ant to one of ``Y = 2^k`` levels, two rows
apart, and the others set its column among ``X``.  The program then walks every
ant through the table, a level a pass, west and east in turn, so an ant on
level ``j`` crosses cell P on pass ``j``, at its own column's step.  There the
one white cell A, just north of P, catches an ``N``: the program has one after
the step of each row with the marked bit, so that ant hops up a row and walks
on beside the rest.  A row with the other bit needs no letter.

Ants now rest on even rows, or on odd ones if they hopped.  Two white walls, a
cell a level each and one column apart, stop both kinds, and the last letters
put one kind on white and leave the other on black.  The next pass starts by
stepping both into one column and running south to a floor cell C, where the
first pass starts painting; each painted cell is entered by a pair such as
``nN``, which steps once whatever its colour, so a pass repaints the same cells.

Size:
    T chars for the steps and one a marked row, T/2 at most; 5X + 15Y to set
    the index, paint and gather, near 17 sqrt T.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.generation.template import InputSlot, TemplateToken


def levels(essential: int) -> int:
    """The level inputs: a level costs 15 characters and a column 5."""
    return (essential - 1) // 2


def folded(
    table: str, weights: Sequence[int], slot: InputSlot, *, marked: str
) -> list[TemplateToken]:
    """Lay the scan out; rows holding ``marked`` hop.  Needs three inputs."""
    u = sum(map(bool, weights))
    k = levels(u)
    rows, cols = 1 << k, 1 << (u - k)
    if marked == "1":
        # Both kinds rest one column west of the walls' nearer one.  C lies
        # west of the walls, and a wall cell above the top level holds its hops.
        start = "sw" + "s" * (2 * rows - 1) + "sSPe" + "nNP" + "neEPnwWP" * rows
        out: list[TemplateToken] = [start + "n" + "e" * (cols + 1)]
    else:
        start = "swee" + "s" * (2 * rows) + "sSPwww" + "nNP" + "neEP"
        out = [start + "nwWPneEP" * (rows - 1) + "nn" + "e" * cols]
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
    for level in range(rows):
        east = level & 1
        row = table[level * cols : (level + 1) * cols][:: -1 if east else 1]
        walk = "we"[east]
        out.append("".join(walk + "N" * (bit == marked) for bit in row))
        # One step more, so that no ant comes down onto A.
        out.append(walk * (level < rows - 1) + "ss")
    out.append("w" * (2 * cols + 1) + ("WnW" if marked == "1" else "N"))
    return out
