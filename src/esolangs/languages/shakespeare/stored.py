"""Shakespeare's table as words on a character's stack, popped down to the row.

A word holds four rows or six and is pushed by ``Remember X.``, where a name or
a noun says its value.  Every character doubles the one before him, which modulo
a prime is each word in turn, so a name costs one short line whatever its word.
Two of them stay on stage: one adds up the row in a loop, and the other holds the
words.  He halves the top one, the word's first row lowest and a 1 above its
last, once a row counted down, and recalls the next when only that 1 is left.
"""

from __future__ import annotations

from collections import Counter
from functools import cache
from itertools import pairwise

LISTEN = "Listen to your heart."
#: One less: spl2c's ``Statement`` takes a value only after ``as ADJ as``.
DECREMENT = "You are as big as the sum of you and a hog."


def you(value: str) -> str:
    """Return the sentence giving the one spoken to ``value``, without its stop.

    spl2c's grammar takes ``You are`` and a constant with its article, a bare
    constant after ``You``, or ``You are as ADJ as`` and any value.
    """
    if value == "zero":
        return "You are zero"
    if value.startswith("a ") and " of " not in value and "twice" not in value:
        return f"You {value[2:]}"
    return f"You are as big as {value}"


#: Rows a word, and the least prime past its values whose numbers 1 doubles to.
PRIMES = {4: 19, 6: 67}


@cache
def power(exponent: int) -> str:
    """Return a short spelling of ``2 ** exponent``, by halves and thirds."""
    spellings = ["a " + "big " * exponent + "joy"] if exponent < 12 else []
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
    spellings = [f"the sum of a joy and {noun(value - 1)}"]
    if value % 2 == 0:
        spellings.append(f"twice {noun(value // 2)}")
    low = value & -value
    if low > 1:
        spellings.append(f"the sum of {noun(low)} and {noun(value - low)}")
    return min(spellings, key=len)


def reads(used: list[bool], one: str = "Ford", two: str = "Ajax") -> str:
    """``two`` hears every input; ``one`` doubles and adds the ``used`` ones."""
    add = f"{two}:{you('the sum of I and twice you')}."
    return "".join(f"{one}:{LISTEN}{add * kept}" for kept in used)


def _heard(used: list[bool], one: str, two: str) -> str:
    """Return :func:`reads`, the longest run of kept inputs in a loop.

    ``one`` starts at 1, so the 1 above his bits tells how many he has.
    """
    ignored = [-1, *(at for at, kept in enumerate(used) if not kept), len(used)]
    start, stop = max(pairwise(ignored), key=lambda run: run[1] - run[0])
    loop = (
        f"Scene II:a.{reads([True], one, two)}"
        f"Are you worse than {power(sum(used[:stop]))}?"
        "If so,let us return to scene II."
    )
    run = min(loop, reads(used[start + 1 : stop], one, two), key=len)
    return reads(used[: start + 1], one, two) + run + reads(used[stop:], one, two)


@cache
def _logs(prime: int) -> dict[int, int]:
    """Return how often 1 doubles to each number below ``prime``."""
    return {pow(2, times, prime): times for times in range(prime - 1)}


def _named(words: list[int], prime: int) -> list[int]:
    """Return the words worth a character, in the order doubling meets them."""
    uses = Counter(words)
    # A name has about six letters, and its character costs 48 to bring on.
    return [word for word in _logs(prime) if uses[word] * (len(noun(word)) - 6) > 48]


def _cast(
    words: list[int], reads: int, pool: tuple[str, ...], prime: int
) -> tuple[str, str, str, dict[int, str]]:
    """Return the play up to its first push, the two on stage, and each word's name.

    The characters enter in pairs and each is a multiple by two of the one before,
    so modulo ``prime`` he is his word; the idle are 0.  The last pair stays.
    """
    named, logs = _named(words, prime), _logs(prime)
    named = [0] * max(len(named) % 2, 2 - len(named)) + named
    # The last two are "I" and "you" in the pushes, and named where they speak.
    uses = Counter(words)
    weight = [uses[word] for word in named[:-2]] + [reads, reads]
    order = sorted(range(len(named)), key=lambda at: -weight[at])
    names = [name for _, name in sorted(zip(order, pool, strict=False))]
    called = {word: noun(word) for word in {*words, *named}}
    scene, last = "", 0
    for at, (word, name) in enumerate(zip(named, names, strict=True)):
        partner = names[at ^ 1]
        if at % 2 == 0:
            scene += "[Exeunt]" * (at > 0) + f"[Enter {name} and {partner}]"
        if word:
            doubled = "twice " * (logs[word] - logs[last]) if last else ""
            before = "I" if at % 2 else names[at - 1]
            scene += f"{partner}:{you(doubled + before if last else noun(word))}."
            called[word] = name
        last = word
    called |= zip(named[-2:], ("I", "you"), strict=True)
    cast = "".join(f"{name},a." for name in names)
    one, two = names[-2:]
    return f"T.{cast}Act I:a.Scene I:a.{scene}", one, two, called


def stored_play(table: str, used: list[bool], pool: tuple[str, ...], size: int) -> str:
    """Return the play storing ``table`` by ``size``; ``used`` marks the kept inputs."""
    padded = table + "0" * (-len(table) % size)
    words = [int(padded[at : at + size][::-1], 2) for at in range(0, len(padded), size)]
    prime = PRIMES[size]
    cast, one, two, called = _cast(words, sum(used), pool, prime)
    heard = _heard(used, one, two)
    scene = "II" + "I" * heard.count("Scene")
    return (
        f"{cast}{one}:"
        + "".join(f"Remember {called[word]}." for word in reversed(words))
        + f"{two}:You joy.{heard}"
        + f"{one}:You joy.Scene {scene}:a.{one}:Are you as good as a joy?"
        "If so,recall I."
        f"If so,you are as big as the sum of {power(size)} and the remainder of the "
        f"quotient between you and {noun(prime)}."
        f"{two}:{DECREMENT}"
        f"Are you worse than {power(sum(used))}?"
        f"{one}:If not,you are as big as the quotient between you and a big joy."
        f"If not,let us return to scene {scene}."
        "You are as big as the remainder of the quotient between you and a big joy."
        "Open your heart."
    )
