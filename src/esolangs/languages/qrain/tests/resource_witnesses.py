"""Witness tables for Qrain's finite resource maxima."""

from itertools import permutations, product


def resource_tables(n: int) -> tuple[str, ...]:
    """Return maximizers for execution, workspace and source size."""
    if n == 9:
        arcs = ["".join(pair) for pair in permutations("d69be8", 2)]
        # Reverse the second pass to keep adjacent pairs of octets distinct.
        pairs = ["d7", *arcs, "67", "97", "b7", "d7"]
        pairs.extend(pair for pair in reversed(arcs) if pair != "8d")
        return ("".join(f"{int(pair, 16):08b}" for pair in pairs),)
    if n == 8:
        pairs = ["".join(pair) for pair in permutations("769be8", 2)]
        # Subdivide two edges through d, preserving all six original degrees.
        for i in (0, 6):
            a, b = pairs[i]
            pairs[i] = a + "d"
            pairs.append("d" + b)
        return ("".join(f"{int(pair, 16):08b}" for pair in pairs),)
    if n in (6, 7):
        # Distinct octets keep every repeat at the four-row level. The
        # first of the tied most frequent blocks, d, becomes the definition.
        digits = "d69be"
        offsets = (1,) if n == 6 else (1, 2, 3)
        pairs = [
            a + digits[(i + offset) % len(digits)]
            for offset in offsets
            for i, a in enumerate(digits)
        ]
        if n == 6:
            pairs.extend(("6d", "b9", "e8"))
        else:
            a, b = pairs.pop()
            pairs.extend((a + "8", "8" + b))
        return ("".join(f"{int(pair, 16):08b}" for pair in pairs),)
    if n == 4:
        return (
            "".join(
                str(int((not (c and d) if b else c or not d) if a else b ^ c ^ d))
                for a, b, c, d in product((False, True), repeat=4)
            ),
        )
    return {
        1: ("01", "10"),
        2: ("1110", "1010", "1001"),
        3: ("11111110", "10111011", "10010110"),
        5: (f"{0xBE6E699B:032b}",),
    }.get(n, ())
