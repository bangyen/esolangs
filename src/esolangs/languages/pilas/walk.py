"""Pilas walk: a loop folds the bytes waiting on the stack into a state.

Every byte is read first, over a 0 that marks the bottom, so the last input is
met first.  State ``i`` is the number ``2 i``, and a pass is

    +  tests  shift  moves  0

``+`` adds a byte, 48 or 49, or at the bottom the 0: only then can the state's
own number meet a test, and its test prints the answer and stops line two,
which ends the run.  The shift leaves ``2 i + bit``, and each such point not yet
its next state's number is moved there.  The 0 re-enters the loop.
"""

from collections.abc import Sequence
from functools import cache

from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import read_at

#: The most states: a greater number would reach a byte's 48.
_STATES = 24
#: Two 1s, two steps apart: ``0{0}`` leaves on one landing over its 0, and of
#: its three steps only one lands them under it.
_STOP = "1~1~"


@cache
def _number(k: int) -> str:
    """Push ``k >= 0``: a digit, a doubling plus a digit, or summed nines."""
    if k <= 9:
        return str(k)
    best = ""
    for digit in range(10):
        half, odd = divmod(k - digit, 2)
        if odd or half < 1:
            continue
        code = _number(half) + ":+" + (f"{digit}+" if digit else "")
        if not best or len(code) < len(best):
            best = code
    if k <= 81:
        nines, rest = divmod(k, 9)
        code = "9" + "9+" * (nines - 1) + (f"{rest}+" if rest else "")
        best = min(best, code, key=len)
    return best


def _add(k: int) -> str:
    """Add ``k`` to the top (nothing for zero)."""
    if not k:
        return ""
    return _number(k) + "+" if k > 0 else _number(-k) + "-"


def _move(c: int, target: int) -> str:
    """Move ``s`` from ``c`` to ``target``; any other ``s`` stays."""
    return ":" + _add(-c) + "{" + _add(target - c) + "1}"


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


def _looped(found: Machine, n: int) -> str:
    """Return the program walking a machine that meets the last input first."""
    tests, less = _tests(found.answers)
    head = "0" + "," * n + _number(2 * found.start) + "0{+" + tests
    targets = {
        2 * state + bit: 2 * to
        for bit, row in enumerate(found.moves)
        for state, to in enumerate(row)
        if to is not None
    }
    return head + _add(less - 48) + _moves(targets) + "0}\n0{0}"


def looped_walk(truth_table: str, n: int) -> str | None:
    """Return the walk, or None where it takes too many states."""
    found = machine(read_at(truth_table, [*reversed(range(n))], n), _STATES)
    return None if found is None else _looped(found, n)
