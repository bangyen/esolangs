r"""Walk a state machine over the inputs, one step's line queued an input.

``;`` is a queue, so its literal schedules the lines: a ``k``-state walk of
four inputs, the third ignored, is ::

    Q s={<start>}
    ;={2,5,5,4,5}
    s><c>->out
    in->
    <N>/<k>^(s\2+in)|<k>->s

Each statement's ``;+1 -> ;`` drops the front and queues a number at the back,
so 2 becomes a 3 behind the inputs, whose lines run once each before the
print.  The first input's number is then in front, and must lie past the end:
the reader it uses is the last line.  ``N`` holds the next states as digits in
base ``k``, and the states that print alike lie on one side of ``c``.
"""

from __future__ import annotations

from esolangs.generation.machine import Machine, machine
from esolangs.runtime.memory import format_integer


def walked(table: str, n: int, kept: tuple[int, ...]) -> str | None:
    """Return the shorter walk, ones above ``c`` or below, if a machine is found."""
    if (found := machine(table)) is None:
        return None
    return min((_walk(found, n, kept, above=above) for above in (True, False)), key=len)


def _walk(found: Machine, n: int, kept: tuple[int, ...], *, above: bool) -> str:
    size = len(found.answers)
    ones = [bool(answer) for answer in found.answers]
    order = sorted(range(size), key=lambda state: ones[state] == above)
    number = {state: i for i, state in enumerate(order)}
    # A move no row makes is a zero digit.
    digits = [
        0 if (to := row[state]) is None else number[to]
        for state in order
        for row in found.moves
    ]
    value = sum(digit * size**i for i, digit in enumerate(digits))
    cut = ones.count(not above) if above else ones.count(True)
    step = f"{format_integer(value)}/{size}^(s\\2+in)|{size}->s"
    essential = set(kept)
    reads = [i in essential for i in range(n)]
    # The first input's reader is the last line.
    kinds = [True] if all(reads) else [not reads[0], reads[0]]
    at = {kind: str(4 + i) for i, kind in enumerate(kinds)}
    schedule = ",".join(["2", *(at[read] for read in reads)])
    shown = f"s>{cut - 1}" if above else f"s<{cut}"
    return "\n".join(
        (
            f"Q s={{{number[found.start]}}}",
            f";={{{schedule}}}",
            f"{shown}->out",
            *(step if kind else "in->" for kind in kinds),
        )
    )
