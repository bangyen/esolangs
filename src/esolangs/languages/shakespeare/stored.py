"""Shakespeare's table as words on a character's stack, popped down to the row.

A word holds five rows and is pushed by ``Remember X.``, where a name or a noun
says its value.  Ford holds the words, then reads: from 1 he doubles and adds
each input, so he ends at ``2**m + row``.  Ajax takes that number, then five off
it per word Ford pops, until below ``2**m``.  He is then ``4 - i`` short of
``2**m - 1`` for the word's row ``i``, and the word is halved as he climbs back,
which leaves that row's answer lowest.
"""

from __future__ import annotations

from collections import Counter
from functools import cache

LISTEN = "Listen to your heart."
#: Rows a word: on three random tables at n=12, 0.878 of six, 0.953 of four.
_SIZE = 5


@cache
def power(exponent: int) -> str:
    """Return a short spelling of ``2 ** exponent``, by halves and thirds."""
    spellings = ["old " * exponent + "joy"] if exponent < 12 else []
    if exponent > 2 and exponent % 2:
        spellings.append("twice " + power(exponent - 1))
    if exponent > 1 and exponent % 2 == 0:
        spellings.append("the square of " + power(exponent // 2))
    if exponent > 2 and exponent % 3 == 0:
        spellings.append("the cube of " + power(exponent // 3))
    return min(spellings, key=len)


@cache
def noun(value: int) -> str:
    """Spell a small number: a power of two, a sum with one, or doubled."""
    if value == 0:
        return "zero"
    if value & (value - 1) == 0:
        return power(value.bit_length() - 1)
    spellings = [f"the sum of joy and {noun(value - 1)}"]
    if value % 2 == 0:
        spellings.append(f"twice {noun(value // 2)}")
    low = value & -value
    if low > 1:
        spellings.append(f"the sum of {noun(low)} and {noun(value - low)}")
    return min(spellings, key=len)


def reads(used: list[bool]) -> str:
    """Read every input into Ajax; Ford doubles and adds the ``used`` ones."""
    add = "Ajax:You are the sum of I and twice you."
    return "".join(f"Ford:{LISTEN}{add * kept}" for kept in used)


def _named(words: list[int], pool: tuple[str, ...]) -> dict[int, str]:
    """Give the most used values a character each, where that is shorter."""
    worth = [
        value
        for value, uses in Counter(words).most_common()
        # A name has about six letters, and an entrance of 46 around the noun.
        if uses * (len(noun(value)) - 6) > 46 + len(noun(value))
    ]
    return dict(zip(worth, pool, strict=False))


def stored_play(table: str, used: list[bool], pool: tuple[str, ...]) -> str:
    """Return the play storing ``table``; ``used`` marks the kept inputs."""
    padded = table + "0" * (-len(table) % _SIZE)
    words = [int(padded[at : at + _SIZE], 2) for at in range(0, len(padded), _SIZE)]
    names = _named(words, tuple(name for name in pool if name not in ("Ajax", "Ford")))
    top = power(len(table).bit_length() - 1)
    return (
        "T."
        + "".join(f"{name},a." for name in ("Ajax", "Ford", *names.values()))
        + "Act I:a.Scene I:a.[Enter Ajax]"
        + "".join(
            f"[Enter {name}]Ajax:You are {noun(value)}.[Exit {name}]"
            for value, name in names.items()
        )
        + "[Enter Ford]Ajax:"
        + "".join(f"Remember {names.get(w) or noun(w)}." for w in reversed(words))
        + "You are joy."
        + reads(used)
        + "Ford:You are I.Scene II:a.Ajax:Recall I."
        f"Ford:You are the difference between you and {noun(_SIZE)}."
        f"Are you worse than {top}?If not,let us return to scene II."
        "Scene III:a.Ford:You are the sum of you and joy."
        f"Are you worse than {top}?"
        "Ajax:If so,you are the quotient between you and old joy."
        "If so,let us return to scene III."
        "You are the remainder of the quotient between you and old joy."
        "Open your heart."
    )
