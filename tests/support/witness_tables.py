"""Named truth tables that stand in for every table of an arity."""

import random

from scripts.docs.evidence import dense as dense


def saturated_residual_levels(n: int) -> int:
    """Count terminal-side internal levels whose subtables fit their positions."""
    if n <= 1:
        return 0
    # With h inputs left, saturation means h+2^h <= n. Only the
    # largest possible power of two can cross n once h is added.
    highest = n.bit_length() - 1
    return highest - (n < highest + (1 << highest))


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


def on_inputs(table: str, kept: tuple[int, ...], n: int) -> str:
    """``table`` over the inputs ``kept``, the other ``n - len(kept)`` ignored."""
    return "".join(
        table[sum((row >> (n - 1 - i) & 1) << k for k, i in enumerate(reversed(kept)))]
        for row in range(1 << n)
    )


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


def structured(n: int) -> list[str]:
    """Run-structured tables that size races fold, split or complement.

    Unequal splits put a one run under a zero top (and the reverse); a
    constant quarter or half sits in each place among random rows; runs,
    periods and sparse rows follow, each again with inputs flipped so its
    runs leave the top.  Period 6 leaves the last input ignored.  Seeded,
    so a failure reproduces.
    """
    size, rng = 1 << n, random.Random(f"structured:{n}")

    def rand(k: int) -> str:
        return format(rng.getrandbits(k), f"0{k}b") if k else ""

    q, h = size // 4, size // 2
    tables = [
        "0" * (h + 1) + "1" * (h - 1),
        "1" * (h + 1) + "0" * (h - 1),
        "0" + "1" * (h - 1) + "0" * h,
        "0" * q + "1" * (size - q),
        "1" * (3 * q + 1) + "0" * (q - 1),
        *(rand(q * i) + "01"[i % 2] * q + rand(size - q * (i + 1)) for i in range(4)),
        "1" * h + rand(h),
        rand(h) + "0" * h,
        ("110" * size)[:size],
        ("110011" * size)[:size],
    ]
    for scale in (4, 32):
        runs, bit = "", rng.randrange(2)
        while len(runs) < size:
            runs += str(bit) * max(1, int(rng.expovariate(1 / scale)))
            bit ^= 1
        tables.append(runs[:size])
    sparse = ["0"] * size
    for row in rng.sample(range(size), max(1, size // 64)):
        sparse[row] = "1"
    tables += ["".join(sparse), "".join(sparse).translate(str.maketrans("01", "10"))]
    flipped = []
    for table in tables:
        mask = sum(
            1 << bit for bit in rng.sample(range(n), min(n, 1 + rng.randrange(2)))
        )
        flipped.append("".join(table[row ^ mask] for row in range(size)))
    return [t for t in dict.fromkeys(tables + flipped) if len(set(t)) == 2]


def bound_shapes(n: int) -> dict[str, str]:
    """Tables whose folds, skips and shared routes broke stated bounds.

    Formulas that priced every input as used, or the widest route alone,
    failed on an ignored input, a constant half or quarter, a count profile
    and complemented blocks (twelve bounds, 2026-12-19).  Seeded, so a
    failure reproduces.
    """
    size, rng = 1 << n, random.Random(f"bound shapes:{n}")
    half, quarter = size // 2, size // 4

    def rand(k: int, ones: float = 0.5) -> str:
        return "".join("01"[rng.random() < ones] for _ in range(k))

    def counted(profile: str) -> str:
        return "".join(profile[row.bit_count()] for row in range(size))

    block = rand(2)
    other = block.translate(str.maketrans("01", "10"))
    shapes = {
        f"ignores {i}": on_inputs(rand(half), tuple(k for k in range(n) if k != i), n)
        for i in range(n)
    }
    shapes |= {
        "zero half, parity": "0" * half + parity(n - 1),
        "half, one half": rand(half) + "1" * half,
        "dense, zero quarter": rand(3 * quarter, 0.85) + "0" * quarter,
        "one quarter": rand(quarter) + "1" * quarter + rand(half),
        "alternating profile": counted(("1" + "10" * n)[: n + 1]),
        "random profile": counted(rand(n + 1)),
        "complemented blocks": "".join(rng.choice((block, other)) for _ in range(half)),
    }
    return shapes


def boundary_rows(
    table: str, rng: random.Random, extra: int = 16, most: int = 48
) -> list[int]:
    """Rows beside changes in ``table`` (at most ``most``), the ends, and
    ``extra`` random rows."""
    size = len(table)
    rows = {0, 1, size - 2, size - 1}
    for row in range(1, size):
        if table[row] != table[row - 1]:
            rows.update((row - 1, row, row + 1))
    rows = {row for row in rows if 0 <= row < size}
    if len(rows) > most:
        rows = set(rng.sample(sorted(rows), most))
    return sorted(rows | set(rng.sample(range(size), min(extra, size))))
