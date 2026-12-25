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
    each where it meets no other, and one with nowhere to go last: the shift left
    over is then 0.
    """
    now = {value: value for value in targets}
    shift = Counter(to - value for value, to in targets.items()).most_common(1)[0][0]
    code = []
    left = [value for value, to in targets.items() if to - value != shift]
    left.sort(key=lambda value: targets[value] == value)
    while left:
        for value in left:
            still = now[value]
            by = shift - (targets[value] - still)
            after = {v: at if v == value else at + by for v, at in now.items()}
            # Only values bound for the same place may meet.
            if [*now.values()].count(still) == 1 and all(
                targets[other] == targets[value]
                for other, at in after.items()
                if at == still
            ):
                break
        else:
            return None
        left.remove(value)
        code.append(merge(still, by))
        now = after
        shift -= by
    return [*code, f"k {shift} x"] if shift else code
