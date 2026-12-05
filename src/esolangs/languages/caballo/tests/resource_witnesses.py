"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _caballo_chain, _morse


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n == 1:
        return ("10",)
    parity = _morse("0110", "1001", n)
    inverse = _morse("1001", "0110", n)
    witnesses = (parity, inverse, _caballo_chain(n))
    if n == 7:
        return (*witnesses, _eight_defects())
    if n == 8:
        return (*witnesses, _fourteen_defects())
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


def _eight_defects() -> str:
    """Pack early defects so the frequently used clean states get late indices."""
    early, late = "1001", "0110"
    forward, backward = early + late, late + early
    sparse, dense, first = "1000", "1011", "1110"
    groups = (
        (first + early, dense + early),
        (sparse + early, early + sparse),
        (sparse + late, forward),
        (late + sparse, forward),
        (dense + late, backward),
        (late + dense, backward),
        (forward, backward),
        (backward, forward),
    )
    return "".join(left + right for left, right in groups)


def _fourteen_defects() -> str:
    """Delay the second clean index while keeping fourteen distinct defects."""
    clean = ("1001", "0110")
    forward, backward = clean[0] + clean[1], clean[1] + clean[0]
    sparse = [pair for block in clean for pair in ("1000" + block, block + "1000")]
    # Register the pricier motifs first and reuse the first cheap state
    # with the other clean partner.
    sparse = [
        "0100" + clean[1],
        clean[1] + "0010",
        *sparse[:2],
        *sparse[:1],
        *sparse[2:],
    ]
    dense = [
        pair
        for tile in ("1011", "1110")
        for block in clean
        for pair in (tile + block, block + tile)
    ][:-1]
    defects = [pair for level in zip(sparse, dense, strict=True) for pair in level]
    return (
        "".join(
            node + (forward if i < 7 else backward) for i, node in enumerate(defects)
        )
        + forward
        + backward
        + backward
        + forward
    )
