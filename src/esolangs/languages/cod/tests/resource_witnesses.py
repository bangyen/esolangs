"""Named witnesses for the generated resource bounds."""


def resource_tables(n: int) -> tuple[str, ...]:
    """Mostly-ones tables that fold nowhere: wide leaves, every node kept."""
    size = 1 << n
    return (
        "1" * (size - 1) + "0",
        "".join("10"[i.bit_count() % 2] for i in range(size)),
    )
