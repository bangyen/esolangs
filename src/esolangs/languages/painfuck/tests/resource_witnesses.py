"""Painfuck truth tables for its resource bounds, attained through n = 4."""

#: Streamed tables of the longest tails: XOR, OR/NOR and the implications.
_SIZE = {1: "11", 2: "0110", 3: "01100111", 4: "0110011101111000"}


def resource_tables(n: int) -> tuple[str, ...]:
    """The size witness, or dear distinct values, and the longest path."""
    if n <= 4:
        steps = "11" if n == 1 else "0" * ((1 << n) - 4) + "1000"
        return _SIZE[n], steps
    # Values 13 and 10 alternate, the dearest pair at offset eight; a count
    # profile that repeats its first output once runs a level a one.
    words = "".join(("1011", "0101", "1010")[cell % 3] for cell in range(1 << n - 2))
    counted = "".join(str(int(r.bit_count() % 2 or not r)) for r in range(1 << n))
    return words, counted
