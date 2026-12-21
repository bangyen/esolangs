"""Shakespeare's table as words on a character's stack, popped down to the row.

A word holds ``k`` rows and is pushed by ``Remember X.``, where a name, a small
noun or an actor says its value.  Three names act:

    stack     holds the words, then reads: from 1 it doubles and adds each
              input, so it ends at ``2**m + row``
    counter   hears the inputs, then takes ``k`` off that per word popped,
              until below ``2**m``
    limit     is ``2**m``

The counter is then ``k - 1 - i`` short of ``2**m - 1`` for the word's row ``i``,
and halves the word as it climbs back, which leaves that row's answer lowest.
"""

from __future__ import annotations

from collections import Counter
from functools import cache

#: Constants spelled without a name.
_ZERO, _ONE = "zero", "joy"
#: Rows a word may hold, and characters a use must save to earn a name: 20 is
#: within 0.3% of the best on random tables, and 0 names every word there is.
_SIZES = range(2, 10)
_FEES = (0, 10, 20, 45)


@cache
def power(exponent: int) -> str:
    """Return a short spelling of ``2 ** exponent``, by halves and thirds."""
    spellings = ["old " * exponent + _ONE] if exponent < 12 else []
    if exponent > 2 and exponent % 2:
        spellings.append("twice " + power(exponent - 1))
    if exponent > 1 and exponent % 2 == 0:
        spellings.append("the square of " + power(exponent // 2))
    if exponent > 2 and exponent % 3 == 0:
        spellings.append("the cube of " + power(exponent // 3))
    return min(spellings, key=len)


def spell(value: int, names: dict[int, str]) -> str:
    """Spell ``value`` by doublings from the nearest named or small value."""
    if value in names:
        return names[value]
    if value < 2:
        return _ONE if value else _ZERO
    if value & (value - 1) == 0:
        return "old " * (value.bit_length() - 1) + _ONE
    half = spell(value // 2, names)
    return f"the sum of joy and twice {half}" if value & 1 else f"twice {half}"


def _words(table: str, size: int) -> list[int]:
    """Return the words top first; a word's first row is its highest bit."""
    padded = table + "0" * (-len(table) % size)
    return [int(padded[at : at + size], 2) for at in range(0, len(padded), size)]


def _named(counts: Counter[int], room: int, fee: int) -> list[int]:
    """Values worth a name at ``fee`` characters a name, the most used first."""
    worth = []
    for value, uses in counts.most_common():
        # Spelled from a named half, a word says 6 or 20 characters more.
        saved = min(len(spell(value, {})) - 6, 20 if value & 1 else 6)
        if value > 1 and uses * saved > fee:
            worth.append(value)
    return worth[:room]


def _read(used: list[bool], counter: str, stack: str, limit: str) -> list[str]:
    """Read every input, folding the used ones into the stack's own value.

    A run of used inputs loops until the value reaches its power of two, when
    that is shorter than a sentence pair for each.
    """
    listen = "Listen to your heart."
    fold = f"{counter}:You are the sum of I and twice you."
    lines: list[str] = []
    speaking = False
    scene = 2
    folded = at = 0
    while at < len(used):
        if not used[at]:
            lines.append(listen if speaking else f"{stack}:{listen}")
            speaking = True
            at += 1
            continue
        stop = next((i for i in range(at, len(used)) if not used[i]), len(used))
        run = stop - at
        folded += run
        bound = limit if folded == sum(used) else power(folded)
        loop = [
            f"Scene {_roman(scene)}:a.",
            f"{stack}:{listen}",
            fold,
            f"Are you worse than {bound}?",
            f"If so,let us return to scene {_roman(scene)}.",
        ]
        plain = [listen if speaking else f"{stack}:{listen}", fold]
        plain += [f"{stack}:{listen}", fold] * (run - 1)
        if sum(map(len, loop)) < sum(map(len, plain)):
            lines += loop
            scene += 1
        else:
            lines += plain
        speaking = False
        at = stop
    return lines


def _roman(number: int) -> str:
    """Return ``number`` < 40 as a scene's numeral."""
    tens, ones = divmod(number, 10)
    return "X" * tens + (
        ""
        if not ones
        else ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX")[ones - 1]
    )


def stored_play(table: str, used: list[bool], pool: tuple[str, ...]) -> str:
    """Return the shortest stored play; ``used`` marks the kept inputs."""
    return min(
        (_play(table, used, size, fee, pool) for size in _SIZES for fee in _FEES),
        key=len,
    )


def _play(
    table: str, used: list[bool], size: int, fee: int, pool: tuple[str, ...]
) -> str:
    """Return the play holding ``size`` rows a word."""
    counter, stack, limit, *pool_left = pool
    words = _words(table, size)
    counts = Counter(words)
    inputs = len(table).bit_length() - 1
    # The actors' own values need no line but their own.
    own = [value for value, _ in counts.most_common() if value > 1][:2]
    rest = Counter({v: uses for v, uses in counts.items() if v not in own})
    ranked = _named(rest, len(pool_left), fee)
    title = dict(zip(ranked, pool_left, strict=False))

    names: dict[int, str] = {}
    parts = [(limit, power(inputs))]
    for value in sorted(title):
        parts.append((title[value], spell(value, names)))
        names[value] = title[value]
    play = ["T."]
    play += [f"{name},a." for name in (counter, stack, limit, *title.values())]
    play += ["Act I:a.", "Scene I:a."]
    if len(parts) % 2:
        name, line = parts.pop()
        tail = [f"[Enter {counter} and {name}]", f"{counter}:You are {line}."]
        tail.append(f"[Exit {name}]")
        entrance = f"[Enter {stack}]"
    else:
        tail, entrance = [], f"[Enter {counter} and {stack}]"
    for (first, one), (second, two) in zip(parts[::2], parts[1::2], strict=True):
        play.append(f"[Enter {first} and {second}]")
        play += [f"{second}:You are {one}.", f"{first}:You are {two}.", "[Exeunt]"]
    play += [*tail, entrance]

    said = dict(zip(own, ("I", "you"), strict=False))
    if own:
        play.append(f"{stack}:You are {spell(own[0], names)}.")
    play.append(f"{counter}:")
    if len(own) > 1:
        play[-1] += f"You are {spell(own[1], names)}."
    for value in reversed(words):
        if value not in said:
            said[value] = spell(value, names)
        play.append(f"Remember {said[value]}.")
    play.append("You are joy.")
    reads = _read(used, counter, stack, limit)
    scene = 2 + sum(line.startswith("Scene ") for line in reads)
    pops, halves = _roman(scene), _roman(scene + 1)
    play += reads
    play += [
        f"{stack}:You are I.",
        f"Scene {pops}:a.",
        f"{counter}:Recall I.",
        f"{stack}:You are the difference between you and {spell(size, names)}.",
        f"Are you worse than {limit}?",
        f"If not,let us return to scene {pops}.",
        f"Scene {halves}:a.",
        f"{stack}:You are the sum of you and joy.",
        f"Are you worse than {limit}?",
        f"{counter}:If so,you are the quotient between you and old joy.",
        f"If so,let us return to scene {halves}.",
        "You are the remainder of the quotient between you and old joy.",
        "Open your heart.",
    ]
    return "".join(play)
