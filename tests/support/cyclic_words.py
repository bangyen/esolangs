"""Random cyclic tag systems, for languages that run them directly.

A step takes the first bit off the word and, if it is a 1, appends the production whose
turn it is.  An empty word halts.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from itertools import cycle


def simulate(productions: Sequence[str], word: str, cap: int) -> str | None:
    """Return the bits in the order they are read, or None if it takes too long."""
    read = ""
    for production in cycle(productions):
        if not word:
            return read
        if len(read) == cap:
            return None
        if word[0] == "1":
            word += production
        read += word[0]
        word = word[1:]
    raise AssertionError


def check_cyclic(
    run: Callable[[Sequence[str], str], str], *, count: int = 40, cap: int = 300
) -> None:
    """Require ``run`` to read the bits that the simulator does.

    The control exchanges the 0s and 1s of the productions.
    """
    rng = random.Random(0)

    def bits(most: int) -> str:
        return "".join(rng.choices("01", k=rng.randint(0, most)))

    checked = caught = 0
    while checked < count:
        productions, word = [bits(5) for _ in range(rng.randint(1, 4))], "1" + bits(6)
        read = simulate(productions, word, cap)
        if read is None or len(read) < 25:
            continue
        shown = run(productions, word)
        assert shown == read, (productions, word)
        swap = str.maketrans("01", "10")
        other = [production.translate(swap) for production in productions]
        caught += simulate(other, word, cap) != shown
        checked += 1
    assert caught > count // 2
