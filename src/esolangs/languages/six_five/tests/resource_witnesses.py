"""Size witnesses for the short trees and marked walks."""

from itertools import permutations, product

_PERMS = tuple(permutations(range(4)))


def _short_table(n: int) -> str:
    """Identity, XOR, controlled XOR, and a selector of binary cofactors."""
    if n <= 2:
        return "".join(str(row.bit_count() % 2) for row in range(1 << n))
    if n == 3:
        return "".join(
            str(int(d ^ (a and b))) for a, b, d in product((False, True), repeat=3)
        )
    return "".join(
        str(int((not c if b else c ^ d) if a else c and (b or d)))
        for a, b, c, d in product((False, True), repeat=4)
    )


def _packed_peak(n: int) -> str:
    """Each pair once a block of four, in a hashed order; the last pair 00.

    Equal pair counts cost the walk the most, and the all-ones row then lands
    on a stored 0, whose decoder key is wider than a negative pair's.
    """
    blocks = (_PERMS[(b * 2654435761 >> 16) % 24] for b in range((1 << n - 3) - 1))
    stored = "".join(f"{pair:02b}" for block in blocks for pair in block)
    return stored + "11100100"


def resource_tables(n: int) -> tuple[str, ...]:
    """Return maximizing short trees and marked walks."""
    if n <= 4:
        return (_short_table(n),)
    if n == 5:
        return (f"{0xD853BE2B:032b}",)
    return (_packed_peak(n),)
