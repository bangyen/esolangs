"""Walk a state machine over the inputs, one loop round an input.

The stack holds the state ``s`` and above it the inputs left, ``n`` at first.  A
round of ``[...]`` takes 1 off that count, which drops a stack at 0, sorts the
stacks by their next input and maps ``s`` by it.  The loop sums the stacks after
every number of rounds, and only those with no input left are kept.

A walk in order needs a state a value of a number's half, so a round may instead
take an input of each half: n=12 a shared bit, 1,175 -> 100 chars.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import cache

from esolangs.generation.machine import Machine, machine, numberings
from esolangs.generation.projection import read_at

#: More states than this lost on every table tried (notes/machine-walk3/cap.py).
_MOST = 31

#: ``9`` swaps the top with the ninth, the deepest input a round can reach.
_DEEPEST = 9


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
    loop = f"[d23((p+dp-)2{zero}+dp2{one})2](p+dp-)"
    return f"q{'i' * found.start}q{'i' * n}{loop}{_ending(found.answers)}"


def stepped(table: str, n: int) -> str | None:
    """Return the shortest walk of two inputs a round, one of each half.

    The first half's next input is on top and the other's always as deep: a
    round swaps the one, spent, for the other and pops that.  An odd input
    pairs with the zeros under the stack.
    """
    half = (n + 1) // 2
    if half < 2 or half + 3 > _DEEPEST:
        return None
    padded = "".join(answer * (2 * half - n + 1) for answer in table)
    order = [at for place in range(half) for at in (place, place + half)]
    if (found := machine(read_at(padded, order, 2 * half), 2 * _MOST)) is None:
        return None
    return min((_step(each, half) for each in numberings(found)), key=len)


def _step(found: Machine, half: int) -> str:
    # The states met before each half's inputs are numbered apart.
    firsts, seconds = {found.start}, set[int]()
    grown = True
    while grown:
        before = len(firsts) + len(seconds)
        for here, there in ((firsts, seconds), (seconds, firsts)):
            there |= {
                to
                for move in found.moves
                for at in here
                if (to := move[at]) is not None
            }
        grown = len(firsts) + len(seconds) > before

    def maps(here: set[int], there: set[int]) -> list[str]:
        code = {None: 0} | {state: at for at, state in enumerate(sorted(there))}
        return [
            _grouped(_mapped(tuple(code[move[at]] for at in sorted(here))))
            for move in found.moves
        ]

    zero, one = maps(firsts, seconds)
    first = f"d23((1+di-)3{zero}+d3{one})3{half + 3}"
    zero, one = maps(seconds, firsts)
    second = f"((p+dp-)2{zero}+dp2{one})2"
    start = "i" * sorted(firsts).index(found.start)
    answers = [found.answers[state] for state in sorted(firsts)]
    return f"q{start}q{'i' * half}[{first}{second}](p+dp-){_ending(answers)}"


def _ending(answers: Sequence[int | None]) -> str:
    """Return the text that takes ``[s, ...]`` to ``[answers[s]]``."""
    held = [bool(answer) for answer in answers]
    # The states from ``high`` on have the last one's answer.
    high = held.index(held[-1])
    end = f"{'d' * high}p"
    return f"({end}(i+-)+p)" if held[-1] else f"(pi+{end}(1+i-))"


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
