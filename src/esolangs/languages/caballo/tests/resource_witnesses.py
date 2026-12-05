"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _caballo_chain, _morse


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n == 1:
        return ("10",)
    parity = _morse("0110", "1001", n)
    inverse = _morse("1001", "0110", n)
    witnesses = (parity, inverse, _caballo_chain(n))
    if n not in (5, 6):
        return witnesses
    flip = str.maketrans("01", "10")
    tiles = [parity[offset : offset + 4] for offset in range(0, len(parity), 4)]
    tiles[0] = "1000"
    if n == 5:
        return (*witnesses, "".join(tiles).translate(flip))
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
    return (*witnesses, size, inverse[:half] + varied)
