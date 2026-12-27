"""A Painter Ant folded scan: the table is read back and forth past one cell.

The generator ships :func:`gathered`, the mirrored layout below whose last pass
also gathers the ants; :func:`folded` is the layout it replaced, kept for the
generator's switch.

The first ``k`` inputs lift the ant to one of ``Y = 2^k`` levels, two rows
apart, and the others set its column among ``X``.  The program then walks every
ant through the table, two levels a pass, west and east in turn, so an ant on
level ``2j`` crosses the cell south of A on pass ``j``, and one on level ``2j+1``
the cell north of it, each at its own column's step.  A is the one white cell
there: after a step an ``N`` lifts the lower ant onto it if its row is a one, and
an ``S`` drops the upper ant, and that ant walks on a row off beside the rest.
Neither letter moves the other ant, and a row of a zero needs none.

The column inputs walk east, away from A, and A stands ``2Y - 2`` rows north
of the walls, so no pass walks the walls' rows and the ants drop onto them after
the last: the width is walked twice a pass (to A and back), where walls beside A
took five.  A level input that is a one erases its mark (``p``), so the level
column blocks no pass.

Ants now rest on even rows, or on odd ones if they hopped.  Two white walls, a
cell a level each and one column apart, stop both kinds, and the last letters
put one kind on white and leave the other on black.  The next pass starts by
stepping both into one column and running south to a floor cell C, where the
first pass starts painting; each painted cell is entered by a pair such as
``nN``, which steps once whatever its colour, so a pass repaints the same cells.

Size:
    T/2 chars for the steps and one a row of a one; O(X + Y) to set the
    index, paint and gather, raced at every k.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.generation.template import InputSlot, TemplateToken


def folded(
    weights: Sequence[int], table: str, slot: InputSlot, k: int
) -> list[TemplateToken] | None:
    """Lay the scan out with ``k`` level inputs, or None: a pass needs two."""
    u = sum(map(bool, weights))
    if u < 4 or not 2 <= k < u:
        return None
    rows, cols = 1 << k, 1 << (u - k)
    drop = 2 * rows - 2
    start = "sw" + "s" * (2 * rows - 1) + "sSPe" + "nNP" + "neEPnwWP" * rows
    out: list[TemplateToken] = [start + "n" * (drop + 1) + "eEPe"]
    rank = 0
    for weight in weights:
        if not weight:
            out += ["nNPs", slot, "sn"]
            continue
        if rank < k:
            out += ["nNPs", slot, "p" + "n" * (2 * (rows >> (rank + 1)) - 1)]
        else:
            step = cols >> (rank - k + 1)
            out += ["nNPeEPWs", slot, "e" * step + "sn"]
        rank += 1
    out.append("s")
    for level in range(0, rows, 2):
        east = level & 2
        lower, upper = (
            table[at * cols : (at + 1) * cols][:: 1 if east else -1]
            for at in (level, level + 1)
        )
        walk = "we"[east >> 1]
        out.append(
            "".join(
                walk + "N" * (low == "1") + "S" * (up == "1")
                for low, up in zip(lower, upper, strict=True)
            )
        )
        out.append(walk + "ssss")
    out.append("s" * drop + "w" * cols + "WnW")
    return out


def gathered(
    weights: Sequence[int], table: str, slot: InputSlot, k: int
) -> list[TemplateToken] | None:
    """Lay the folded scan out so its last pass walks the ants into the walls, or None.

    The mirror of :func:`folded`: column inputs walk west, A stands east of the
    level column, so pass 0 runs east and the last (an even count) west, at a
    second cell A' in the walls' rows.  The last pass reads its two levels at A'
    and the same ``w`` steps walk every ant into the wall, so no gather walk
    follows.  Ants step only onto white, so the wall is one solid white column
    with pattern cells beside it on the rows a hopped ant stops on; ``Ww`` leaves
    a hopped ant on the wall and steps the others onto black.  The next pass
    starts with ``E`` and runs south down the wall to the origin.
    """
    u = sum(map(bool, weights))
    if u < 4 or not 2 <= k < u:
        return None
    rows, cols = 1 << k, 1 << (u - k)
    second = 3 - 2 * rows  # A's row
    # Paint the wall north from the origin, a pattern cell west of each hop row.
    paint = "".join(
        "nNP" + "wWPeE" * ((y - second) % 4 == 0) for y in range(-1, second - 2, -1)
    )
    start = "E" + "S" * (2 * rows - 2) + "P" + paint
    out: list[TemplateToken] = [start + "eEeEsSP" + "n" * (2 * rows - 1) + "nNPw"]
    rank = 0
    for weight in weights:
        if not weight:
            out += ["nNPs", slot, "sn"]
            continue
        if rank < k:
            out += ["nNPs", slot, "p" + "n" * (2 * (rows >> (rank + 1)) - 1)]
        else:
            step = cols >> (rank - k + 1)
            out += ["nNPwWPEs", slot, "w" * step + "sn"]
        rank += 1
    out.append("s")
    for level in range(0, rows, 2):
        east = not level & 2
        lower, upper = (
            table[at * cols : (at + 1) * cols][:: -1 if east else 1]
            for at in (level, level + 1)
        )
        walk = "we"[east]
        out.append(
            "".join(
                walk + "N" * (low == "1") + "S" * (up == "1")
                for low, up in zip(lower, upper, strict=True)
            )
        )
        if level + 2 < rows:
            out.append(walk + "ssss" + ("s" * 2 * rows if level + 4 >= rows else ""))
    out.append("wWw")
    return out
