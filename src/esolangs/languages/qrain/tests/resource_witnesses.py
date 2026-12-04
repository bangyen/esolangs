"""Tables attaining the default Qrain source bounds."""

from esolangs.languages.qrain.lookup import suffix_bits


def octets() -> tuple[int, ...]:
    """Pair eight balanced octets ending in 01 with their complements."""
    first = [
        x for x in range(128) if x.bit_count() == 4 and x % 4 == 1 and x // 16 != x % 16
    ][:8]
    return (*first, *(255 - x for x in first))


def resource_tables(n: int) -> tuple[str, ...]:
    """Use distinct aligned blocks while balancing the two output polarities."""
    if n == 1:
        return "01", "10"
    if n == 2:
        return "1110", "1010", "1001"
    k = suffix_bits(n)
    m = max(0, (n - 6) // 2)
    alphabet = octets()
    blocks = []
    for i in range(1 << (n - 3)):
        if n < 7:
            flip = ((i >> (k - 3)) & 1) ^ (n == 3)
            rank = (i & 7) ^ (8 * flip)
        else:
            v = i % (1 << m)
            rank = ((i >> m) & 15) ^ (8 * (v.bit_count() % 2))
            slope = i >> (m + 4)
            while v:
                if v & 1:
                    rank ^= slope & 7
                slope >>= 3
                v >>= 1
        blocks.append(alphabet[rank ^ 1])
    # At three inputs the only word ends in zero. With two or more
    # words the two endings balance, and one fewer set bit ties the decoders.
    if n > 3:
        first = blocks[0]
        blocks[0] = first ^ (1 << (first.bit_length() - 1))
    return ("".join(f"{x:08b}" for x in blocks),)
