"""Named witnesses for REFRACTRAN resource maxima."""

from random import Random


def resource_tables(n: int) -> tuple[str, ...]:
    """Include a source maximizer through four inputs, a random table past them."""
    if n >= 5:
        return (f"{Random(1847).getrandbits(1 << n):0{1 << n}b}",)
    return {1: ("01",), 2: ("0001",), 3: ("11010010",), 4: ("1000011101111111",)}[n]
