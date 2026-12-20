"""Named witnesses for the generated resource bounds."""

from esolangs.languages.cod.proof_formulas import worst_table


def resource_tables(n: int) -> tuple[str, ...]:
    """The widest table, a mostly-ones table and parity, which keeps every node."""
    size = 1 << n
    return (
        worst_table(n)[0],
        "1" * (size - 1) + "0",
        "".join("10"[i.bit_count() % 2] for i in range(size)),
    )
