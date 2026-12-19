"""Attaining tables for worst-case source size."""

import random


def resource_tables(n: int) -> tuple[str, ...]:
    """Two repeated quarters with complementary seven-period backgrounds.

    From seven inputs, the pair lookup's costliest ranking in a random order.
    """
    if n <= 2:
        return (("10", "1110")[n - 1],)
    if n > 6:
        each = 1 << (n - 3)
        pairs = ["00"] * (each + 1) + ["10", "11"] * each + ["01"] * (each - 1)
        random.Random(n).shuffle(pairs)
        return ("".join(pairs),)
    length = 1 << (n - 2)
    first = ("1110100" * ((length + 6) // 7))[:length]
    other = "1" + first[1:].translate(str.maketrans("01", "10"))
    return (first + other + other + first,)
