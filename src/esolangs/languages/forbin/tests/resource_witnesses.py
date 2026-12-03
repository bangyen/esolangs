"""Named witnesses for the generated resource bounds."""

from tests.proofs._witness_builders import _forbin_worst


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n in (21, 22):
        words = [f"{i:016b}" for i in range(1 << 16)]
        table = "".join(
            word + words[(i + offset) % len(words)]
            for offset in range(1, 1 + (1 << (n - 21)))
            for i, word in enumerate(words)
        )
        return (table,)
    original = _forbin_worst(n)
    if n == 5:
        return (original, "00000000111111110000000100000010")
    if 6 <= n <= 20:
        blocks = 1 << (n - 4)
        first = int(n < 20)
        table = "".join(f"{i:016b}" for i in range(first, first + blocks))
        return (original, table)
    return (original,)
