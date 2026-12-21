"""Witnesses for !dragon!eater!67!loves!eating!children!'s resource bounds."""

import random


def resource_tables(n: int) -> tuple[str, ...]:
    """Parity tests every level; the size witness maximizes every node.

    The worst last-level node is ``10`` (6 chars) beside ``00`` (2); above
    that, the two orders of the worst pair stay distinct at every level.
    From n=4 the chunk lookup ships, dearest where items change every chunk.
    """
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    if n == 1:
        return (parity, "10")
    a, b = "0010", "1000"
    for _ in range(n - 2):
        a, b = a + b, b + a
    shuffled = f"{random.Random(1847).getrandbits(1 << n):0{1 << n}b}"
    # The longest program over every four-input table.
    longest = ("1110101100010100",) if n == 4 else ()
    return (parity, a, b, *((shuffled,) if n >= 4 else ()), *longest, *_dearest(n))


def _dearest(n: int) -> tuple[str, ...]:
    """The chunk lookup's most characters, n = 5..7: every item 3, 1, 3, ...

    but item 0, on 3, 0, 2, 0, ...: a character less, and the item inputs
    essential.  From n = 8 the shared route undercuts it.
    """
    if not 5 <= n <= 7:
        return ()
    chunk, item = n - 1 - n // 2, n // 2
    pair = {0: "00", 1: "01", 2: "11", 3: "10"}
    rows = []
    for k in range(1 << chunk):
        for i in range(1 << item):
            if k == 0:
                rows.append(pair[3])
            else:
                rows.append(pair[(2, 0)[k % 2] if i == 0 else (3, 1)[k % 2]])
    return ("".join(rows),)
