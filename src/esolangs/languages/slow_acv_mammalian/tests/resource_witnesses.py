"""Projection witnesses for the default Mammalian dialect."""


def projected_parity(n: int, mask: int) -> str:
    """Use exactly the subset of inputs selected by mask."""
    return "".join(str((row & mask).bit_count() % 2) for row in range(1 << n))


def positional_witness(n: int) -> str:
    """Flip parity at row one: asymmetric, so the full positional layout stays."""
    table = projected_parity(n, (1 << n) - 1)
    return table[0] + "0" + table[2:]


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the positional witness from n=2, plus the longest projection to n=8.

    The full set is not always longest below n=9: a one-input projection is
    at n=2 and 3, a four-input one at n=6 and a seven-input one at n=8,
    where the merges fall unluckily.
    """
    if n < 2:
        return ()
    if n > 8:
        return (positional_witness(n),)
    from esolangs.languages.slow_acv_mammalian.generator import slow_acv_mammalian

    longest = max(
        (projected_parity(n, mask) for mask in range(1, 1 << n)),
        key=lambda table: len(slow_acv_mammalian(table)),
    )
    return (positional_witness(n), longest)


def large_size_tables(n: int) -> tuple[str, ...] | None:
    """Use just the attaining positional table at the large size checks."""
    return (positional_witness(n),) if n >= 13 else None
