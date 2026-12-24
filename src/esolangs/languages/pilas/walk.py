"""Pilas walk: a loop folds the bytes waiting on the stack into a state.

Every byte is read first, over a 0 that marks the bottom, so the last input is
met first.  State ``i`` is the number ``2 i``, and a pass is

    +  tests  shift  moves  0

``+`` adds a byte, 48 or 49, or at the bottom the 0: only then can the state's
own number meet a test, and its test prints the answer and stops line two,
which ends the run.  The shift leaves ``2 i + bit + o``, and each such point not
yet its next state's number is moved there.  The 0 re-enters the loop.
"""

from collections.abc import Iterator, Sequence

from esolangs.generation.machine import Machine, machine, numberings
from esolangs.generation.projection import read_at
from esolangs.languages.pilas.shared import _add, _move, _number

#: The most states: a greater number would reach a byte's 48.
_STATES = 24
#: Offsets tried either side of 0: each fixes other points in place.
_OFFSETS = 3
#: Two 1s, two steps apart: ``0{0}`` leaves on one landing over its 0, and of
#: its three steps only one lands them under it.
_STOP = "1~1~"


def _tests(answers: Sequence[bool | None]) -> tuple[str, int]:
    """Return the tests for the bottom and what they have subtracted.

    A state moves onto the next with its answer; the last one prints.
    """
    code = []
    at = 0
    for state, answer in enumerate(answers):
        if answer is None:
            continue
        code.append(_add(at - 2 * state))
        at = 2 * state
        later = [s for s in range(state + 1, len(answers)) if answers[s] is answer]
        if later:
            code.append(":{" + _add(2 * (later[0] - state)) + "1}")
        else:
            code.append(":{" + _number(48 + answer) + "." + _STOP + "}")
    return "".join(code), at


def _moves(targets: dict[int, int]) -> str:
    """Move each point to its target, none onto one still to be moved."""
    pending = {point: to for point, to in targets.items() if point != to}
    spare = max([*targets, *targets.values()]) + 1
    code = []
    while pending:
        free = [point for point, to in pending.items() if to not in pending]
        point = next(iter(free or pending))
        if not free:
            # Each leads round a cycle: a point on it waits on an unused number.
            for _ in pending:
                point = pending[point]
        to = pending.pop(point)
        if not free:
            pending[spare] = to
            to = spare
            spare += 1
        code.append(_move(point, to))
    return "".join(code)


def looped(found: Machine, n: int) -> Iterator[str]:
    """Yield the programs walking a machine that meets the last input first."""
    tests, less = _tests(found.answers)
    head = "0" + "," * n + _number(2 * found.start) + "0{+" + tests
    for offset in range(-_OFFSETS, _OFFSETS + 1):
        targets = {
            2 * state + bit + offset: 2 * to
            for bit, row in enumerate(found.moves)
            for state, to in enumerate(row)
            if to is not None
        }
        shift = _add(offset + less - 48)
        yield head + shift + _moves(targets) + "0}\n0{0}"


def walk_pilas(truth_table: str, n: int) -> str | None:
    """Return the shortest walk, or None where it takes too many states."""
    found = machine(read_at(truth_table, [*reversed(range(n))], n), _STATES)
    if found is None:
        return None
    # The offset is raced within a numbering, so 15 outcomes cover all 56.
    shortest = [min(looped(numbered, n), key=len) for numbered in numberings(found)]
    return min(shortest, key=len)
