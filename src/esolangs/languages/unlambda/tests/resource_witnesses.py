"""Resource maxima from exhaustive small tables."""

from functools import cache
from itertools import product

FIVE_INPUT_SIZE_WITNESS = "00010010011010010001011001001001"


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


def resource_tables(n: int) -> tuple[str, ...]:
    """Return execution and source witnesses."""
    if n == 4:
        workspace = "".join(
            str(int(c ^ b if a else c and (d ^ b)))
            for a, b, c, d in product((False, True), repeat=4)
        )
        return workspace, "1110110111000011"
    if n == 5:
        return (FIVE_INPUT_SIZE_WITNESS,)
    if n >= 6:
        return (_large_size_witness(n),)
    return (("10", "1110", "11101011")[n - 1],) if n <= 3 else ()
