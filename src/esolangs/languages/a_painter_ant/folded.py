"""A Painter Ant folded scan: the table is read back and forth past one cell.

The first ``k`` inputs lift the ant to one of ``Y = 2^k`` levels, two rows
apart, and the others set its column among ``X``.  The program then walks every
ant through the table, two levels a pass, east and west in turn, so an ant on
level ``2j`` crosses the cell south of A on pass ``j``, and one on level ``2j+1``
the cell north of it, each at its own column's step.  A is the one white cell
there: after a step an ``N`` lifts the lower ant onto it if its row is a one, and
an ``S`` drops the upper ant, and that ant walks on a row off beside the rest.
Neither letter moves the other ant, and a row of a zero needs none.

The column inputs walk west, away from A, and A stands ``2Y - 2`` rows north
of the walls, so no pass walks the walls' rows and the ants drop onto them after
the last.  The last pass (an even count) runs west at a second white cell A' in
the walls' rows: the same ``w`` steps that read its two levels walk every ant
into the wall.  Ants step only onto white, so the wall is one solid white column
with pattern cells beside it on the rows a hopped ant stops on; ``Ww`` leaves a
hopped ant on the wall and steps the others onto black.

Every input is a gadget that leaves no paint (:func:`_level`, :func:`_column`),
and before the inputs the ant walks the box every row's ants reach, so the
final grid and its box are the same on every row.  After the gather ``ew``
moves a hopped ant east of the wall and the others two west of it, both slide
south to a floor cell, and ``nWeEPWeE`` takes both to Q, east of the wall's foot:
white for a one.  The pass starts on Q, erases it, paints the floors and steps
onto the wall's foot, where the build starts; each painted cell is entered by a
pair such as ``nN``, which steps once whatever its colour, so a pass repaints
the same cells.

Size:
    T/2 chars for the steps and one a row of a one; O(X + Y) to set the
    index, paint, walk the box and gather, raced at every k.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.generation.template import InputSlot, TemplateToken


def gathered(
    weights: Sequence[int], table: str, slot: InputSlot, k: int
) -> list[TemplateToken] | None:
    """Lay the folded scan out with ``k`` level inputs, or None: a pass needs two.

    Column inputs walk west, A stands east of the level column, so pass 0 runs
    east and the last (an even count) west, at A' in the walls' rows, whose
    ``w`` steps walk every ant into the wall.
    """
    u = sum(map(bool, weights))
    if u < 4 or not 2 <= k < u:
        return None
    rows, cols = 1 << k, 1 << (u - k)
    second = 3 - 2 * rows  # A's row
    # Paint the wall north from its foot, a pattern cell west of each hop row.
    paint = "".join(
        "nNP" + "wWPeE" * ((y - second) % 4 == 0) for y in range(-1, second - 2, -1)
    )
    # From Q: the floors two rows down, east and west of the wall, then its foot.
    start = "pssSPwwwWPneenN" + "P" + paint
    # Up to the top level, which the inputs lower, and the row above it, then
    # the columns the inputs and passes reach on either side: the box every
    # row reaches.
    box = (
        "n" * (2 * rows - 1)
        + "w" * cols
        + "e" * (2 * cols + 1)
        + "w" * (cols + 1)
        + "s"
    )
    out: list[TemplateToken] = [
        start + "eEeEsSP" + "n" * (2 * rows - 1) + "nNPw" + box + "w"
    ]
    rank = 0
    for weight in weights:
        if not weight:
            out += ["P", slot, "Sp"]
            continue
        if rank < k:
            out += _level(slot, 2 * (rows >> (rank + 1)))
        else:
            out += _column(slot, cols >> (rank - k + 1))
        rank += 1
    out.append("es")
    for level in range(0, rows, 2):
        east = not level & 2
        # The inputs lower an ant from the top, so a pass's level 2j holds
        # row block Y - 1 - 2j.
        lower, upper = (
            table[(rows - 1 - at) * cols : (rows - at) * cols][:: -1 if east else 1]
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
    out.append("wWw" + "ew" + "s" * (2 * rows - 1) + "nWeEPWeE")
    return out


def _level(slot: InputSlot, drop: int) -> list[TemplateToken]:
    """Lower a one ``drop`` rows; the zero, blocked by its own white start, returns."""
    return ["P", slot, "p" + "s" * drop + "Sp"]


def _column(slot: InputSlot, step: int) -> list[TemplateToken]:
    """Walk a zero ``step`` columns west; the one waits beside its white start."""
    return ["P", slot, "ewSp" + "w" * step + "Wp"]
