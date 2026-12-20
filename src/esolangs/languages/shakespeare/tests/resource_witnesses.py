"""Witnesses for the play's length, commands and held bits."""

import random

#: Longest plays, exhaustive over every table.
_LONGEST = {1: "10", 2: "1101", 3: "00101011", 4: "0010101010101011"}


def _even_words(n: int, size: int) -> str:
    """Use every word of ``size`` rows equally often, in a seeded order."""
    rows = 1 << n
    words = [at % (1 << size) for at in range(-(-rows // size))]
    random.Random(size).shuffle(words)
    return "".join(f"{word:0{size}b}" for word in words)[:rows]


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the longest plays known, and a sparse table for the number."""
    sparse = "0" * ((1 << n) - 1) + "1"
    if n in _LONGEST:
        return (_LONGEST[n], sparse)
    return (_even_words(n, 4), _even_words(n, 5), sparse)
