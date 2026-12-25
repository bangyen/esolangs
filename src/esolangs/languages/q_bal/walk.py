r"""Walk a state machine over the inputs, one step's line queued an input.

``;`` is a queue, so its literal schedules the lines: a ``k``-state walk of
four inputs is ::

    Q s={<start>}
    ;={2,4,4,4,4}
    s<<ones>->out
    <N>/<k>^(s\2+in)|<k>->s

Each statement's ``;+1 -> ;`` drops the front and queues a number at the back,
so 2 becomes a 3 behind the inputs, whose lines run once each before the
print.  The first input's number is then in front, and is past the end.  ``N``
holds the next states as digits in base ``k``, the states that print 1 first.
"""

from __future__ import annotations

from esolangs.generation.machine import machine
from esolangs.runtime.memory import format_integer


def walked(table: str) -> str | None:
    """Return the walk, or None past the states tried."""
    if (found := machine(table)) is None:
        return None
    size = len(found.answers)
    order = sorted(range(size), key=lambda state: not found.answers[state])
    # A move no row makes is a zero digit.
    value = sum(
        order.index(to) * size**place
        for place, to in enumerate(row[state] for state in order for row in found.moves)
        if to is not None
    )
    schedule = ",4" * (len(table).bit_length() - 1)
    return (
        f"Q s={{{order.index(found.start)}}}\n;={{2{schedule}}}\n"
        f"s<{sum(map(bool, found.answers))}->out\n"
        f"{format_integer(value)}/{size}^(s\\2+in)|{size}->s"
    )
