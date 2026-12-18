"""Resource maxima from exhaustive small tables."""

from functools import cache
from itertools import product

FIVE_INPUT_SIZE_WITNESS = "00010010011010010001011001001001"

# _SIX_1020 attains the bound-share tree's 1041T/64 - 21 at n=6, which the
# pair list now undercuts; the seven-input witness joins
# two 1018 bodies whose five-input halves share no three-input block, so
# the root binds nothing (hill climbing stalled at 2060).
_SIX_1020 = "1000000101110110001001110001111011010110110110010110100111100111"
SEVEN_INPUT_SIZE_WITNESS = (
    "0010110001110011010010000110010010010001100101101101011011100001"
    "0001011000011001011010011011011101001100100000110111011011101101"
)


_SIX_INPUT_SIZE_SEEDS = (
    "0001100001111100001000110100101100100111101111000011010011011110",
    "0001001111011110010010001011110000011000001110110010010001111100",
)


def _translate(table: str, mask: int) -> str:
    """Flip inputs and complement the result iff the last input is flipped."""
    return "".join(
        str(int(table[row ^ mask]) ^ (mask & 1)) for row in range(len(table))
    )


def _size_seed(n: int, family: int) -> str:
    """Build a large-source seed through nine inputs."""
    table = _SIX_INPUT_SIZE_SEEDS[family]
    for bit in range(n - 6):
        table += _translate(table, 1 << bit)
    return table


def _size_palette(color: int) -> str:
    """Select one of sixteen nine-input seeds with disjoint six-input blocks."""
    return _translate(_size_seed(9, color >> 3), (color & 7) << 3)


def _large_size_witness(n: int) -> str:
    """Keep binding targets distinct within each four-level reach."""

    @cache
    def subtree(arity: int, color: int) -> str:
        if arity == 9:
            return _size_palette(color)
        # Each of the next four forks changes a different color bit.
        bit = 1 << ((arity - 10) % 4)
        return subtree(arity - 1, color) + subtree(arity - 1, color ^ bit)

    return _size_seed(n, 0) if n <= 9 else subtree(n, 0)


@cache
def exact_size_witness(n: int, color: int = 0) -> str:
    """Ship 1041T/64 - 21 from seven inputs: no node above seven binds.

    The leaves are the sixteen low-input translates of the seven-input
    witness; their 128 four-input blocks are distinct. Each fork above
    seven inputs flips a different color bit across any four levels, so
    no node sees a repeat within its four-level reach and every body
    costs 23 plus its halves.
    """
    if n == 7:
        return _translate(SEVEN_INPUT_SIZE_WITNESS, color)
    bit = 1 << ((n - 8) % 4)
    return exact_size_witness(n - 1, color) + exact_size_witness(n - 1, color ^ bit)


def _perturbed_parity_witness(n: int) -> str:
    """Flip one bit per 16- or 32-bit parity block to exceed 12T + 39n - 8."""
    step = 16 if n <= 9 else 32
    bits = [i.bit_count() & 1 for i in range(1 << n)]
    for start in range(0, len(bits), step):
        bits[start + ((start // step) % step)] ^= 1
    return "".join(map(str, bits))


def resource_tables(n: int) -> tuple[str, ...]:
    """Return execution and source witnesses."""
    if n == 4:
        workspace = "".join(
            str(int(c ^ b if a else c and (d ^ b)))
            for a, b, c, d in product((False, True), repeat=4)
        )
        # 0001001000110110 attains the exhaustive size maximum, 246.
        return workspace, "1110110111000011", "0001001000110110"
    parity = "".join(str(row.bit_count() & 1) for row in range(1 << n))
    if n == 5:
        return (FIVE_INPUT_SIZE_WITNESS, parity)
    if n == 6:
        return (_large_size_witness(n), _SIX_1020, parity)
    if n == 7:
        return (_large_size_witness(n), SEVEN_INPUT_SIZE_WITNESS)
    if 8 <= n <= 10:
        return (
            _large_size_witness(n),
            exact_size_witness(n),
            _perturbed_parity_witness(n),
        )
    if n >= 11:
        return (_large_size_witness(n), exact_size_witness(n))
    return (("10", "1110", "11101011")[n - 1],) if n <= 3 else ()
