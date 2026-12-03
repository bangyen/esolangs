"""Ordered nonzero pairs filling each sweep along an all-zero path."""

from itertools import islice, permutations

from esolangs.languages.markont.proof_formulas import small_profile


def _size_table(n: int) -> str:
    """Cover the nonzero children, then use the most expensive remaining pairs."""
    _, profile = small_profile(n)
    blocks: list[str] = []
    for depth in reversed(range(len(profile))):
        _, leaf = profile[depth]
        width = 1 << (n - depth - 1)
        parents = profile[depth - 1][0] if depth else 1
        zero = "0" * width
        children = [*blocks, *(["1" * width] if leaf else [])]
        count = len(children)
        cover = (
            [(children[i], children[(i + 1) % count]) for i in range(0, count, 2)]
            if count > 1
            else []
        )
        pairs = dict.fromkeys(
            [
                *cover,
                *permutations(children, 2),
                *((zero, c) for c in children),
                *((c, zero) for c in children),
                *((c, c) for c in blocks),
            ]
        )
        blocks = [lo + hi for lo, hi in islice(pairs, parents)]
    return blocks[0]


def resource_tables(n: int) -> tuple[str, ...]:
    """Return a table attaining the worst command count."""
    finite = (
        "01",
        "0110",
        "01100011",
        "0110100000111101",
        "01101000001111010100101100011110",
    )
    if n <= len(finite):
        return finite[n - 1], _size_table(n)
    k = 1
    while 1 << (k + 1) <= n - k - 1:
        k += 1
    width = 1 << k
    count = (1 << width) - 1
    pairs = 1 << (n - k - 1)
    first = count ^ (1 << (width - 2))

    def mask(index: int) -> str:
        return f"{1 + (first - 1 + index) % count:0{width}b}"

    shift = (count + 1) // 2 if pairs < count else 1
    return ("".join(mask(i) + mask(i + shift + i // count) for i in range(pairs)),)
