"""Named witnesses for the Trml resource bounds."""

import random

#: Exhaustive maxima: size, commands and workspace at n = 4, the fold with
#: a skipped bit at n = 3, and a name on every level at n = 6.
_SMALL = {
    3: ("00010111", "00001111"),
    4: ("0001000101111011", "0001001101010111", "0101011001101010"),
    6: ("1010011010010010100100101001100110100110100100101001101010010010",),
}


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the maxima's tables, from n = 8 one that names each level."""
    if n < 8:
        return _SMALL.get(n, ())
    return (named_path(n), *((even_blocks(n),) if n in _EVEN_SEED else ()))


#: Shuffles whose eight-row subtables repeat too little to be worth a name.
_EVEN_SEED = {8: 1, 9: 192}


def even_blocks(n: int) -> str:
    """Return every four-row block equally often: all 14 names, both constants."""
    blocks = [f"{i % 16:04b}" for i in range(1 << (n - 2))]
    random.Random(_EVEN_SEED[n]).shuffle(blocks)
    return "".join(blocks)


def named_path(n: int) -> str:
    """Return a table whose first row expands a name at every depth from two.

    ``path[k]`` is one half of ``path[k + 1]``, and the other half repeats
    ``path[k - 1]`` beside random rows, so each is used twice and is long;
    the middle quarters repeat the short ones, which need more uses.
    """
    rng = random.Random(1847)

    def rows(height: int) -> str:
        return "".join(rng.choices("01", k=1 << height))

    path = ["", "01", "0110"]
    while len(path) < n - 1:
        path.append(path[-1] + path[-2] + rows(len(path) - 2))
    left = path[-2] + path[3] + rows(3) + path[3] + rows(3)
    right = path[5] + path[4] + path[3] + rows(3)
    for height in range(5, n - 3):
        left += rows(height)
        right += rows(height + 1)
    return path[-1] + left + right + path[-1]
