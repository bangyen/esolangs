"""Walk a state machine over the inputs, one loop round an input.

Under the state's value lies an item an input: a 0, and ``end`` for the last.  A
round reads its input into ``2s + b``, moves that to the next state's value and
adds the item.  The sums with ``end`` then move to their answers' characters, 48
and 49, and on either of those the loop's test is a 0.
"""

from __future__ import annotations

from collections import Counter

from esolangs.generation.machine import machine


def merge(c: int, w: int) -> str:
    """Return the code adding ``w`` to a top that is not ``c``."""
    return f"g k {-c} x z o k {w} x k 0 r x"


#: Leave on a 48 or 49 a 0 above it, on others another number.
_TEST = f"g k -48 x {merge(1, 1)} k -1 x"
#: More states than this lost on every table tried (notes/machine-walk3/cap.py).
_MOST = 31


def walked(table: str, n: int) -> str | None:
    """Return the walk with the states valued from 0 on, if a machine is found."""
    if (found := machine(table, _MOST)) is None:
        return None
    values = range(len(found.answers))
    read = _moved(
        {
            2 * value + 48 + bit: values[to]
            for bit, half in enumerate(found.moves)
            for value, to in zip(values, half, strict=True)
            if to is not None
        }
    )
    answers = {
        value: 48 + answer
        for value, answer in zip(values, found.answers, strict=True)
        if answer is not None
    }
    # The first state's sum with ``end`` is its answer already.
    first = min(answers)
    end = answers[first] - first
    ends = {value + end: answer for value, answer in answers.items()}
    last = _moved({value: value for value in values} | ends)
    if read is None or last is None:
        return None
    items = [f"k {end}", *["k 0"][: n - 1], *["g"] * (n - 2)]
    start = f"k {found.start} k 1 z o g x a x"
    return " ".join([*items, start, *read, "x", *last, _TEST, "r o y"])


def _moved(targets: dict[int, int]) -> list[str] | None:
    """Return the code taking each value to its target, or None if two meet.

    The values with the commonest way to go move together, all others by a merge
    each.  Beside the rest, such a value goes from its own place to another.  A
    value starting there goes first, so the merges follow those chains from
    their ends, and a chain that closes has no order.
    """
    shift = Counter(to - value for value, to in targets.items()).most_common(1)[0][0]
    places = {v: to - shift for v, to in targets.items() if to - v != shift}
    code = []
    moved = 0
    for value in [*places]:
        chain: dict[int, int] = {}
        at = value
        while at in places:
            chain[at] = places.pop(at)
            at = chain[at]
        if at in chain:
            return None
        for start, place in reversed(chain.items()):
            code.append(merge(start + moved, start - place))
            moved += start - place
    return [*code, f"k {shift - moved} x"] if shift != moved else code
