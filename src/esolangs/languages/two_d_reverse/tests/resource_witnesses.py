"""The widest stored row, longest index detour and four-command output exit."""

import random

from esolangs.languages.two_d_reverse.proof_formulas import geometry, scaling_terms

# n=3: the largest shipped program (99 characters), by exhaustion over all
# 256 three-input tables.
_WIDE_N3 = "11111001"

# Execution maxima: n=1 (14, table 10), n=2 (65, table 0110) —
# n=1 and 2 proved by exhaustion over every table.
_MAXIMA = {1: "10", 2: "0110", 3: "00011001"}


def widest_pairs(n: int) -> str:
    """A 00 row on top, a row of 01 and 11 at the bottom, every pair as often.

    No choice of codes is then cheaper than two commands a cell, and the
    padded top row is as wide as three a cell make it (n >= 7).
    """
    geo = scaling_terms(n, "")
    columns, rows = geo["A"], geo["B"]
    each = columns * rows // 4
    rng = random.Random(2)
    bottom = ["11", *(rng.choice(["01", "11"]) for _ in range(columns - 1))]
    rest = ["00"] * (each - columns) + ["10"] * each
    for pair in ("01", "11"):
        rest += [pair] * (each - bottom.count(pair))
    rng.shuffle(rest)
    pairs = [*bottom, *rest, *["00"] * columns]
    return "".join(pair[k] for k in (0, 1) for pair in pairs)


def resource_tables(n: int) -> tuple[str, ...]:
    """A full first memory row over seeded bits, and full lower rows.

    The lookup's steps and workspace depend only on the densest row once
    every input is read; its size on every lower row, so the second table
    fills all but the top row, which keeps every input essential.  Random
    rows keep the diagram wider than the lookup from n = 5 (seed 1 loses
    at 5); from n = 7 its rows ship paired cells, whose widest table is
    :func:`widest_pairs`; below 5 the diagram wins on every full-row table,
    so the lookup maxima are bounds there, not reached.
    """
    columns = geometry(n, "")["A"]
    rng = random.Random(2)
    rest = (1 << n) - columns
    tables = ("1" * columns + "".join(rng.choice("01") for _ in range(rest)),)
    if n > 1:
        rng = random.Random(2)
        top = "".join(rng.choice("01") for _ in range(columns))
        tables += ("1" * rest + top,)
    if n == 3:
        tables += (_WIDE_N3,)
    if n == 4:  # Workspace and execution maxima; every table run.
        tables += ("1111111101111011", "1111111100010010")
    if n >= 7:
        tables += (widest_pairs(n),)
    if n in _MAXIMA:
        tables += (_MAXIMA[n],)
    return tables
