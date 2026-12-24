"""Walk a state machine over the inputs, one loop round an input.

Under the state's value lies an item an input: a 0, and ``end`` for the last.  A
round reads its input into ``2s + b``, moves that to the next state's value and
adds the item.  The sums with ``end`` then move to their answers' characters, 48
and 49, and on either of those the loop's test is a 0.
"""

from __future__ import annotations

from collections import Counter

from esolangs.generation.machine import Machine, machine, numberings
from esolangs.languages.kxgxyo.shared import merge

#: Leave on a 48 or 49 a 0 above it, on others another number.
_TEST = f"g k -48 x {merge(1, 1)} k -1 x"
#: More states than this lost on every table tried (notes/machine-walk3/cap.py).
_MOST = 31


def walked(table: str, n: int) -> str | None:
    """Return the shortest walk, if a machine is found."""
    if (found := machine(table, _MOST)) is None:
        return None
    walks = (_walk(each, n) for each in numberings(found))
    return min(filter(None, walks), key=len, default=None)


def _walk(found: Machine, n: int) -> str | None:
    """Return the walk with the states valued from 0 on.

    Three lower starts too saved 0.06% (notes/machine-walk3/fewer.py).
    """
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
    if read is None:
        return None
    walks = []
    # One state's sum with ``end`` is its answer already.
    for end in sorted({answer - value for value, answer in answers.items()}):
        ends = {value + end: answer for value, answer in answers.items()}
        if not ends.keys().isdisjoint(values):
            continue
        if (last := _moved({value: value for value in values} | ends)) is None:
            continue
        items = [f"k {end}", *["k 0"][: n - 1], *["g"] * (n - 2)]
        start = f"k {found.start} k 1 z o g x a x"
        walks.append(" ".join([*items, start, *read, "x", *last, _TEST, "r o y"]))
    return min(walks, key=len, default=None)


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
