"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _caballo_chain, _morse


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n == 1:
        return ("10",)
    parity = _morse("0110", "1001", n)
    inverse = _morse("1001", "0110", n)
    # Alternating but for the last row: every input essential, a run
    # boundary at nearly every row, the lookup's most entries and runs.
    alternating = ("10" * (1 << n))[: (1 << n) - 1] + "1"
    witnesses = (parity, inverse, _caballo_chain(n), alternating)
    # The exhaustive size maxima: 31, 59 and 105.  From n=5 the bound's
    # 174, 298 and 530, found by hill-climbing emitted size.
    longest = {
        2: "1001",
        3: "01110110",
        4: "1001110010010010",
        5: "01001001110010110010011100010010",
        6: "1001110010110010011100100111001001001001110010111001110010110010",
        7: "10011100100111001001110010011100"
        "10011100100111001001110010010010"
        "11100100100111001001110010011100"
        "10011100100111001001110010110010",
    }
    if n in longest and n not in (5, 6):
        return (*witnesses, longest[n])
    if n in (8, 9):
        return (*witnesses, _balanced(n))
    if n not in (5, 6):
        return witnesses
    flip = str.maketrans("01", "10")
    tiles = [parity[offset : offset + 4] for offset in range(0, len(parity), 4)]
    tiles[0] = "1000"
    if n == 5:
        return (*witnesses, "".join(tiles).translate(flip), longest[n])
    # Separate the sparse tiles at the root, then offset one lost one.
    tiles[len(tiles) // 2] = "1000"
    tiles[len(tiles) // 4] = "1011"
    size = "".join(tiles).translate(flip)
    # Vary the compiled first arm so the other retains its nested frame peak.
    half = len(inverse) // 2
    varied = "".join(
        tile + inverse[offset + 4 : offset + 8]
        for offset, tile in zip(
            range(half, len(inverse), 8),
            ("1000", "1011", "0010", "1101"),
            strict=True,
        )
    )
    return (*witnesses, size, inverse[:half] + varied, longest[n])


def _balanced(n: int) -> str:
    """Blocks 10011100 and 100100, four to one from a half: size_terms' U.

    The first is the paired lookup's costliest cycle, the second the plain
    lookup's; four to one is the 64/19 balance (16 rows in 19 of the first).
    """
    table, acc = "", 5
    while len(table) < 1 << n:
        acc += 8
        table += "10011100" if acc >= 10 else "100100"
        acc -= 10 * (acc >= 10)
    table = table[: 1 << n]
    return table[:-2] + "10" if table.endswith("00") else table
