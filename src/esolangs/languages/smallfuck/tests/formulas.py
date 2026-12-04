"""Tables attaining the Smallfuck source-size bounds."""

from tests.support.witness_tables import indexed_octets


def resource_tables(n: int) -> tuple[str, ...]:
    """Balance both word polarities and keep every aligned prefix split."""
    if n <= 5:
        return {
            3: ("10011000",),
            4: ("1101101110000111",),
            5: ("11011000101110000111010001111011",),
        }.get(n, ())
    if n <= 10:
        words = []
        for i in range(1 << (n - 2)):
            rank = (i ^ (i >> 3) ^ (i >> 6)) & 7
            word = 4 * (rank // 2) + 1 + rank % 2
            words.append(f"{word:04b}")
        return ("".join(words),)
    blocks = indexed_octets(n)
    # One extra mark ties the inverse price after its output flip.
    blocks[0] |= 128
    return ("".join(f"{x:08b}" for x in blocks),)


def large_size_tables(n: int) -> tuple[str, ...] | None:
    """Above the original nine-input corpus only source size needs a witness."""
    return resource_tables(n) if n > 9 else None
