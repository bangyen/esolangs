"""Walk a state machine over the inputs, one loop round an input.

The stack holds the state ``s`` and above it the inputs left, ``n`` at first.  A
round of ``[...]`` takes 1 off that count, which drops a stack at 0, sorts the
stacks by their next input and maps ``s`` by it.  The loop sums the stacks after
every number of rounds, and only those with no input left are kept.
"""

from __future__ import annotations

from functools import cache

from esolangs.generation.machine import Machine, machine, numberings

#: More states than this lost on every table tried (notes/machine-walk3/cap.py).
_MOST = 31


def walked(table: str, n: int) -> str | None:
    """Return the shortest walk, if a machine is found."""
    if (found := machine(table, _MOST)) is None:
        return None
    return min((_walk(each, n) for each in numberings(found)), key=len)


def _walk(found: Machine, n: int) -> str:
    zero, one = (
        _grouped(_mapped(tuple(found.start if to is None else to for to in half)))
        for half in found.moves
    )
    answers = [bool(answer) for answer in found.answers]
    # The states from ``high`` on have the last one's answer.
    high = answers.index(answers[-1])
    end = f"{'d' * high}p"
    end = f"({end}(i+-)+p)" if answers[-1] else f"(pi+{end}(1+i-))"
    return f"q{'i' * found.start}q{'i' * n}[d23((p+dp-)2{zero}+dp2{one})2](p+dp-){end}"


def _grouped(text: str) -> str:
    return f"({text})" if "+" in text else text


def _mapped(targets: tuple[int, ...]) -> str:
    """Return the shortest text here that takes a top ``s`` to ``targets[s]``."""

    @cache
    def rest(at: int) -> str:
        """Map a top ``s - at``, the smaller ones being gone."""
        left = targets[at:]
        same = "pq" + "i" * left[0]
        run = next((i for i, to in enumerate(left) if to != left[0]), len(left))
        ways = [same] if run == len(left) else []
        if left[0] >= 0 and all(to == left[0] + i for i, to in enumerate(left)):
            ways.append("i" * left[0] or "1")
        if not ways:
            ways.append(f"(1+di-){'i' * left[0]}+d{_grouped(rest(at + 1))}")
            if run > 1:
                ways.append(f"{same}+{'d' * run}({rest(at + run)}+{same}-)")
        return min(ways, key=len)

    return rest(0)
