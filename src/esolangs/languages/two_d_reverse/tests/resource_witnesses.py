"""The widest stored row, longest index detour and four-command output exit."""

import random

from esolangs.languages.two_d_reverse.interpreter import _BACK, _SLASH, _STEP
from esolangs.languages.two_d_reverse.proof_formulas import geometry

# n=4: a table whose lookup reaches the scaling formula (189 characters),
# found by exhaustive search over all 65536 four-input tables. It is not
# a full-row table, so the docstring's "bounds there" still holds for those.
_WIDE_N4 = "1101100111111111"

# Execution maxima: n=1 (14, table 10), n=2 (25, table 0110), n=3 (85,
# table 00011001) — all proved by exhaustion over every table.
_MAXIMA = {1: "10", 2: "0110", 3: "00011001"}


def _critical_leaf_table(n: int) -> str:
    """The spatial tree's maximum, attained: rightmost leaf per row is 1.

    Replicate _spatial_tree's branch recursion, recording each leaf's row
    (cy, or cy+1 when heading west) and center cx; the rightmost leaf
    extending each row is set to 1 and the rest are seeded random bits.
    Every row's last_x is then maximal, so _chars(spatial) equals A(n),
    and the random rest keeps the diagram far above A(n) (12M/44M/167M
    chars at n=14/15/16 against A(n) 1.8M/2.8M/7.3M), so the table ships
    exactly A(n) at n=14, 15, 16.
    """
    east, _north, west, _south = range(4)
    width, height = 14 << (n // 2), 14 << ((n + 1) // 2)
    left, top = 2 * n + 4, 3
    rightmost: dict[int, tuple[int, int]] = {}

    def branch(x: int, y: int, w: int, h: int, heading: int, lo: int, hi: int) -> None:
        cx, cy = x + w // 2, y + h // 2
        if hi - lo == 1:
            row = cy + 1 if heading == west else cy
            if row not in rightmost or cx > rightmost[row][1]:
                rightmost[row] = (lo, cx)
            return
        mid = (lo + hi) // 2
        for bit, way in enumerate((_SLASH[heading], _BACK[heading])):
            dx, dy = _STEP[way]
            cw, ch = (w // 2, h) if dx else (w, h // 2)
            branch(
                x + cw * (dx > 0),
                y + ch * (dy > 0),
                cw,
                ch,
                way,
                lo if not bit else mid,
                mid if not bit else hi,
            )

    branch(left, top, width, height, east, 0, 1 << n)
    rng = random.Random(7)
    table = [rng.choice("01") for _ in range(1 << n)]
    for lo, _ in rightmost.values():
        table[lo] = "1"
    return "".join(table)


def resource_tables(n: int) -> tuple[str, ...]:
    """A full first memory row over seeded bits.

    The lookup's size, steps and workspace depend only on that row once
    every input is read.  Random rows keep the diagram wider than the lookup
    from n = 5 to 13 (seed 1 loses at 5); below 5 the diagram wins on every
    full-row table, so the lookup maxima are bounds there, not reached.
    """
    columns = geometry(n, "")["A"]
    rng = random.Random(2)
    rest = (1 << n) - columns
    tables = ("1" * columns + "".join(rng.choice("01") for _ in range(rest)),)
    if n == 4:
        tables += (_WIDE_N4,)
    if n in _MAXIMA:
        tables += (_MAXIMA[n],)
    if n >= 14:
        tables += (_critical_leaf_table(n),)
    return tables
