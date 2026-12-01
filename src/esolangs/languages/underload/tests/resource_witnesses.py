"""Named witnesses for the generated resource bounds."""

from functools import cache

from esolangs.generation.projection import reflected_table
from tests.proofs._witnesses import _underload_worst

SIX_INPUT_SIZE_WITNESS = (
    "1111110000100101100101010101101010000101111101100101101000110101"
)


_SEVEN_INPUT_SIZE_WITNESS = (
    "000000100011101101110111100011010011000111000110101111000011001100"
    "11011111000000000011010111001111011010001110110011000110100110"
)


def _translate(table: str, mask: int, flip: int = 0) -> str:
    """Flip input bits in decision order and optionally complement the answer."""
    return "".join(str(int(table[row ^ mask]) ^ flip) for row in range(len(table)))


def _size_seed(n: int) -> str:
    """Build the seven- through ten-input seeds in decision order."""
    table = reflected_table(_SEVEN_INPUT_SIZE_WITNESS, 7)
    for mask, flip in ((49, 0), (17, 1), (282, 1))[: n - 7]:
        table += _translate(table, mask, flip)
    return table


def _size_palette(seed: str, color: int) -> str:
    """Translate a ten-input seed using four bits outside its seed span."""
    return _translate(seed, (color & 7) | ((color & 8) << 1))


def _large_size_witness(n: int) -> str:
    """Build a maximum by keeping the next four levels distinct."""
    seed = _size_seed(min(n, 10))

    @cache
    def subtree(arity: int, color: int) -> str:
        if arity == 10:
            return _size_palette(seed, color)
        # Four successive forks flip four distinct color bits. Every
        # descendant at a fixed distance through four forks has its own
        # color, recoverable from the first seven-input block.
        bit = 1 << ((arity - 11) % 4)
        return subtree(arity - 1, color) + subtree(arity - 1, color ^ bit)

    table = seed if n <= 10 else subtree(n, 0)
    return reflected_table(table, n)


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
    extra = (size[n - 1] if n <= len(size) else _large_size_witness(n),)
    previous = (_underload_worst(n),) if n >= 3 else ()
    return (*previous, *extra)
