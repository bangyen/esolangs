"""The simplest Container generator: each input is held a tick for each row it adds.

``R`` counts the ticks a 1 is held, so it ends at the row.  One jump lifts it over
the thresholds for a single tick, in which ``OUT`` adds up the table's steps.
"""


def plain(table: str) -> str:
    size = len(table)
    n = size.bit_length() - 1
    reads = ["1 T>=0", "-2 T>=1"]
    for i in range(1, n):
        at = size - (size >> i)
        reads += [f"2 T>={at}", f"-2 T>={at + 1}"]
    steps = [
        f"{int(table[row]) - int(table[row - 1])} R>={size + row}"
        for row in range(1, size)
        if table[row] != table[row - 1]
    ]
    lines = ["T:", "1 T>=0", ":", *reads, "IN:", "R:", "1 IN>=49"]
    lines += [f"{size} T>={size - 1}", f"-{3 * size} T>={size}"]
    lines += [f"OUT={48 + int(table[0])}:", *steps]
    lines += ["PRINT:", f"1 T>={size + 1}", "EXIT=1:", f"-1 T>={size + 2}"]
    return "\n".join(lines)


ROUTES = {
    "tree": ("_container_tree", None),
    "packed lookup": ("_packed_program", None),
    "signed weights": ("signed_sums", ()),
    "split": ("split_lookups", ()),
    "state walk": ("walks", ()),
}
