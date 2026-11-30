"""Named witnesses for the generated resource bounds."""

from tests.proofs._witness_builders import _smu_worst


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n != 10:
        return (_smu_worst(n),)

    # Place the twice-used types first in dependency order. Tied frequent
    # keys receive the short names in reverse order.
    common = (0, 5, 10, 15, 1, 2, 3, 4)
    rare = [value for value in range(16) if value not in common]
    edges = list(zip(rare, common, strict=True)) + list(zip(common, rare, strict=True))
    edges += [(a, b) for a in common for b in common if a != b][:48]
    blocks = [f"{a:04b}{b:04b}" for a, b in edges]
    return (_smu_worst(n), "".join(blocks + blocks[1:] + blocks[:1]))
