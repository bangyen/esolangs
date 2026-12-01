"""Named witnesses for the generated resource bounds."""

FIVE_INPUT_SIZE_WITNESS = "11101011101111101001011001101001"


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the five-input size maximizer."""
    return (FIVE_INPUT_SIZE_WITNESS,) if n == 5 else ()
