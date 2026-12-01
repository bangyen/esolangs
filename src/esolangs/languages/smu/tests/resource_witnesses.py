"""Named witnesses for the generated resource bounds."""

from tests.proofs._witness_builders import _smu_worst


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n == 13:
        # Each byte occurs in three distinct pairs. Only the opposite-byte
        # pairs repeat, and their rotation keeps the next level unshared.
        pads = [17 * i for i in range(16)]
        alphabet = [i for i in range(256) if i not in pads] + pads
        cycle = [(i, (i + 1) % 256) for i in range(256)]
        opposite = [(i, i + 128) for i in range(128)]
        pairs = cycle + opposite + opposite[1:] + opposite[:1]
        table = "".join(f"{alphabet[i]:08b}" for pair in pairs for i in pair)
        return (_smu_worst(n), table)
    if n not in (10, 11):
        return (_smu_worst(n),)

    # Place the twice-used types first in dependency order. Tied frequent
    # keys receive the short names in reverse order.
    common = (0, 5, 10, 15, 1, 2, 3, 4)
    if n == 11:
        common += (6, 7, 8, 9)
    rare = [value for value in range(16) if value not in common]
    offset = n - 10
    edges = [(value, common[i]) for i, value in enumerate(rare)]
    edges += [(common[i + offset], value) for i, value in enumerate(rare)]
    edges += [(a, b) for a in common for b in common if a != b][
        : (1 << (n - 4)) - len(edges)
    ]
    blocks = [f"{a:04b}{b:04b}" for a, b in edges]
    return (_smu_worst(n), "".join(blocks + blocks[1:] + blocks[:1]))
