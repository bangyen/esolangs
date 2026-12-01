"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _underload_worst

SIX_INPUT_SIZE_WITNESS = (
    "1111110000100101100101010101101010000101111101100101101000110101"
)


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    size = (
        "10",
        "1001",
        "10010110",
        "1001011001101001",
        "11111100110000111110011100111100",
        SIX_INPUT_SIZE_WITNESS,
    )
    extra = (size[n - 1],) if 1 <= n <= len(size) else ()
    previous = (_underload_worst(n),) if n >= 3 else ()
    return (*previous, *extra)
