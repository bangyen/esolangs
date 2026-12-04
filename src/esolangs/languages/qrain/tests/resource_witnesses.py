"""Tables attaining the default Qrain source bounds."""

from esolangs.languages.qrain.lookup import suffix_bits
from tests.support.witness_tables import balanced_octets, indexed_octets


def resource_tables(n: int) -> tuple[str, ...]:
    """Use distinct aligned blocks while balancing the two output polarities."""
    if n == 1:
        return "01", "10"
    if n == 2:
        return "1110", "1010", "1001"
    if n >= 7:
        blocks = indexed_octets(n)
    else:
        k = suffix_bits(n)
        alphabet = balanced_octets()
        blocks = []
        for i in range(1 << (n - 3)):
            flip = ((i >> (k - 3)) & 1) ^ (n == 3)
            blocks.append(alphabet[(i & 7) ^ (8 * flip) ^ 1])
    # At three inputs the only word ends in zero. With two or more
    # words the two endings balance, and one fewer set bit ties the decoders.
    if n > 3:
        first = blocks[0]
        blocks[0] = first ^ (1 << (first.bit_length() - 1))
    return ("".join(f"{x:08b}" for x in blocks),)
