"""Named witnesses for the generated resource bounds."""

from random import Random


def balanced_pairs(n: int) -> str:
    """Rows in pairs, as many of each, which no word paints cheaper.

    The last, 10, is held as 2 and decodes through every guard.
    """
    pairs = ["00", "01", "10", "11"] * (1 << (n - 3))
    pairs.remove("10")
    Random(1847).shuffle(pairs)
    return "".join(pairs) + "10"
