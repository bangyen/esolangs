"""Named truth tables that stand in for every table of an arity."""

import random

from esolangs.generation.decision import saturated_residual_levels
from scripts.docs.evidence import dense as dense


def witnesses(n: int) -> list[str]:
    """Return the distinct witness tables for ``n`` inputs."""
    size = 1 << n
    tables = [
        "0" * size,
        "1" * size,
        "0" * (size - 1) + "1",
        "0" * (size // 2) + "1" * (size // 2),
        parity(n),
        format(random.Random(n).getrandbits(size), f"0{size}b"),
    ]
    return list(dict.fromkeys(tables))


def unfoldable_or(n: int) -> str:
    """OR with one zero a 32-row block, so no 64-row span is constant.

    The zero sits at the block number's base-32 digit sum mod 32: every
    input stays essential and, through n = 5, this is OR (row 0 false).
    The table integer stays as wide as ``2**T - 2`` while a constant-run
    fold finds nothing to fold.
    """

    def offset(block: int) -> int:
        total = 0
        while block:
            block, digit = divmod(block, 32)
            total += digit
        return total % 32

    return "".join(
        "0" if row % 32 == offset(row // 32) else "1" for row in range(1 << n)
    )


def row_bits(row: int, n: int) -> list[int]:
    """A table row's ``n`` input bits, most significant first."""
    return [row >> (n - 1 - i) & 1 for i in range(n)]


def parity(n: int) -> str:
    """The ``n``-input parity table: every input matters at every row."""
    return "".join(str(row.bit_count() & 1) for row in range(1 << n))


def nested_dense(n: int) -> str:
    """A dense table whose every arity extends the one below it."""
    return dense(n, b"nested-dense")


def _drawing(template: str) -> str:
    """The template as the drawing the reorder bar compares."""
    return template


def _one_minterm(n: int) -> str:
    """A single 1, which makes every input essential at minimum size."""
    return "1" + "0" * (2**n - 1)


XOR = "0110"


#: Every one- and two-input table, in numeric order within each arity.
SMALL_TABLES = tuple(format(i, f"0{2**n}b") for n in (1, 2) for i in range(2**2**n))


def split_residuals(n: int) -> int:
    """Most distinct split residuals: differing halves at each depth."""
    return sum(
        min(2**d, 2 ** (2 ** (n - d)) - 2 ** (2 ** (n - d - 1))) for d in range(n)
    )


def second_last_zero(n: int) -> str:
    """Return the table whose only zero is the penultimate row."""
    return "1" * ((1 << n) - 2) + "01"


def asymmetric(n: int) -> tuple[str, ...]:
    """Parity, zero, one and AND with row 1 flipped: positional, never counted.

    Flipping one of the n one-input rows breaks symmetry, so lookups that count
    set inputs on symmetric tables still build their positional walk here.
    """
    if n < 2:
        return ()
    rest = (1 << n) - 2
    return (
        parity(n)[0] + "0" + parity(n)[2:],
        "01" + "0" * rest,
        "10" + "1" * rest,
        "01" + "0" * (rest - 1) + "1",
    )


def balanced_octets() -> tuple[int, ...]:
    """Pair eight balanced octets ending in 01 with their complements."""
    first = [
        x for x in range(128) if x.bit_count() == 4 and x % 4 == 1 and x // 16 != x % 16
    ][:8]
    return (*first, *(255 - x for x in first))


def indexed_octets(n: int) -> list[int]:
    """Balance octet ranks within each block and identify blocks by their slopes."""
    alphabet = balanced_octets()
    m = (n - 6) // 2
    blocks = []
    for i in range(1 << (n - 3)):
        v = i % (1 << m)
        rank = ((i >> m) & 15) ^ (8 * (v.bit_count() % 2))
        slope = i >> (m + 4)
        while v:
            if v & 1:
                rank ^= slope & 7
            slope >>= 3
            v >>= 1
        blocks.append(alphabet[rank ^ 1])
    return blocks


def uniform_word_cycle(n: int) -> str:
    """Cover each suffix word equally with distinct ordered pairs above it."""
    height = saturated_residual_levels(n)
    width = 1 << height
    alphabet = 1 << width
    pairs = 1 << (n - height - 1)
    words = (
        iter(range(alphabet))
        if pairs == alphabet // 2
        else (
            word
            for shift in range(1, pairs // alphabet + 1)
            for i in range(alphabet)
            for word in (i, (i + shift) % alphabet)
        )
    )
    return "".join(f"{word:0{width}b}" for word in words)


def narrow_automaton(n: int, states: int, seed: int) -> str:
    """A random automaton's parity: at most ``states`` subtables a level."""
    rng = random.Random(seed)
    step = [[rng.randrange(states) for _ in range(2 * states)] for _ in range(n)]
    rows = []
    for row in range(1 << n):
        state = 0
        for depth in range(n):
            state = step[depth][2 * state + (row >> (n - 1 - depth) & 1)]
        rows.append("01"[state % 2])
    return "".join(rows)


def mod3_narrow(n: int) -> str:
    """A level-dependent mod-3 counter: s <- 2s + x + d, answer s == 1.

    Three subtables a level from the third and never symmetric past n = 2:
    a narrow table whose levels share no node.
    """
    rows = []
    for row in range(1 << n):
        state = 0
        for depth in range(n):
            state = (2 * state + (row >> (n - 1 - depth) & 1) + depth) % 3
        rows.append("1" if state == 1 else "0")
    return "".join(rows)
