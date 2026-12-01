"""Named witnesses for the generated resource bounds."""

from itertools import islice, product

from esolangs.generation.projection import reflected_table
from tests.proofs._witness_builders import _codesick_chars_worst
from tests.proofs._witnesses import _codesick_worst


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 2:
        return ()
    witnesses = (_codesick_worst(n), _codesick_chars_worst(n))
    if n <= 3:
        return (
            *witnesses,
            "".join(str((row ^ (row >> (n - 1))) & 1) for row in range(1 << n)),
        )
    if n == 4:
        return (
            *witnesses,
            "".join(
                str(int(a ^ (d if b else c)))
                for a, b, c, d in product((False, True), repeat=4)
            ),
        )
    return (*witnesses, size_witness(n)) if n <= 11 else witnesses


def size_witness(n: int) -> str:
    """Cover the four-row layer with the required singleton references."""
    if n == 11:
        bottom = tuple("".join(bits) for bits in product("01", repeat=4))
        first, second = "00001111", "11110000"
        # Repeat the two cheapest names as paired children so neither fuses.
        rest = (
            a + b
            for a, b in product(bottom, repeat=2)
            if a + b not in ("0" * 8, "1" * 8, first, second)
        )
        return reflected_table(first * 2 + second * 2 + "".join(rest), n)

    bottom = ("00", "11", "01", "10")
    if n == 5:
        word = "".join(a + b for a in bottom[2:] for b in bottom)
        return reflected_table(word, n)

    level = [
        a + b
        for a, b in product(bottom, repeat=2)
        if (a, b) not in (("00", "00"), ("11", "11"))
    ]
    if n == 6:
        # Twelve children are unique, and the other two appear twice.
        blocks = [a + b for a, b in zip(level[:12:2], level[1:12:2], strict=True)]
        blocks.extend((level[12] + level[13], level[13] + level[12]))
    else:
        # The first cyclic offset gives every child two incoming edges.
        pairs = (
            a + level[(index + shift) % 14]
            for shift in range(1, 14)
            for index, a in enumerate(level)
        )
        blocks = list(islice(pairs, 1 << (n - 3)))
    return reflected_table("".join(blocks), n)
