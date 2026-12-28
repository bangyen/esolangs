"""Suffolk that walks a state machine, one input a pass of its own loop.

The program reruns itself, so one step's text reads every input and the state
stays in a cell; a pass counter lets only the last one print.  The next state
is a countdown sweep over ``2 * state + bit``, about 4 characters a unit the
next state changes: n=12 two adjacent ones, 4,911 -> 460 chars
(2026-12-26).
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.generation.machine import Machine, machine

#: The countdown, the pass gate, the state, the fallen steps, the input's
#: presence and the pass count: a read costs its cell's
#: index.
_DOWN, _GATE, _STATE, _FALLS, _SEEN, _PASS = range(6)


def _write(cell: int) -> str:
    """``cell <- max(0, cell + 1 - acc)``, clearing pointer and accumulator."""
    return ">" * cell + "!"


def _read(cell: int) -> str:
    return ">" * cell + "<"


def _set(cell: int, value: int) -> str:
    """Set ``cell`` to a positive constant: reading it cancels the old value."""
    return _read(cell) + _write(cell) * value


def _nor(target: int, operand: int) -> str:
    """``target <- max(0, 1 - operand)``."""
    return _read(target) + _read(operand) + _write(target)


def amplify(need: int, step: int, read: int, least: int = 1) -> tuple[int, int]:
    """Return the cheapest ``(m, k)`` with ``(1 + m) k >= need`` and ``m >= least``.

    A flag raised to 1 + m by m steps of ``step`` characters, then read k times
    at ``read`` characters, outweighs ``need``: a fixed formula, no search.
    """
    return min(
        ((m, -(-need // (1 + m))) for m in range(least, need)),
        key=lambda pair: step * pair[0] + read * pair[1],
    )


def walk(table: str, n: int) -> str | None:
    """Return the walk, or None for a constant, one input or past the cap.

    Every pass reads an input, so the machine moves on ignored ones too.
    """
    if n < 2 or len(set(table)) == 1:
        return None
    found = machine(table)
    return None if found is None else _render(found, n)


def _render(found: Machine, n: int) -> str:
    # State cell values: 0 before the first input, then 2 up, the states
    # answering 0 first so one subtraction tells the answer.
    order = sorted(range(len(found.answers)), key=lambda s: bool(found.answers[s]))
    code = {state: value for value, state in enumerate(order)}
    zeros = sum(not answer for answer in found.answers)
    values: list[int] = []
    for state in (found.start, None, *order):
        for half in found.moves:
            to = None if state is None else half[state]
            # An unreached move repeats the entry before it, which costs nothing.
            values.append(code[to] if to is not None else (values or [0])[-1])
    size = len(values)

    # Presence <- 1 + bit, or 0 at EOF, where ``,`` gives 0 for 48 or 49.
    out = [_write(_DOWN), _set(_DOWN, _ASCII_ZERO), ",", _write(_DOWN)]
    out += [_set(_SEEN, 1), _read(_DOWN), _write(_SEEN)]
    # D <- size - 1 - (2 * state + bit).
    out += [_set(_DOWN, size - 1), _read(_STATE) * 2, _read(_SEEN), _write(_DOWN)]
    out.append(_sweep(values))
    out.append(_read(_FALLS) + _write(_STATE))  # the next state, one down
    return "".join(out) + _shown(n, len(order), zeros)


def _sweep(values: Sequence[int]) -> str:
    """Count the steps up to the value indexed, the cell's down from the last."""
    out = [_set(_GATE, 2)]
    out += [_read(cell) + _read(_GATE) + _write(cell) for cell in (_STATE, _FALLS)]
    # Rounds from the last entry down count the steps up to the one indexed.
    steps = [after - before for before, after in pairwise([0, *values])]
    for index, step in enumerate(reversed(steps)):
        if index:
            out.append(_read(_GATE) + _write(_DOWN))
        cell = _STATE if step > 0 else _FALLS
        out.append((_read(_DOWN) + _write(cell)) * abs(step))
    return "".join(out)


def _shown(n: int, states: int, zeros: int) -> str:
    """Count the pass, and on a record's last print the state's answer."""
    # A pass adds two to its count, here and at the end, but none at EOF, so
    # the gate is 0 only on a record's last input.
    out = [_nor(_SEEN, _SEEN), _read(_SEEN) * 2, _write(_PASS)]
    out += [_set(_GATE, 2 * n - 2), _read(_PASS) + _write(_GATE)]
    out += [_set(_FALLS, zeros), _read(_STATE) + _write(_FALLS)]
    out += [_nor(_DOWN, _FALLS), _nor(_FALLS, _DOWN)]
    # 49 + answer on the last pass, else 0, which prints nothing.
    shown = _ASCII_ZERO + 1
    out.append(_set(_DOWN, shown))
    # SEEN <- 1 on the last pass, else 0; GATE <- (1 + m)(1 - SEEN), read k times.
    step = _read(_SEEN) + _write(_GATE)
    m, k = amplify(shown + 1, len(step), len(_read(_GATE)))
    out += [_nor(_SEEN, _GATE), _nor(_GATE, _SEEN), step * m]
    out.append(_read(_FALLS) + _read(_GATE) * k + _write(_DOWN))
    # What was printed also clears the count and the state for the next record.
    out += [_read(_DOWN), ".", _write(_PASS)]
    out += [_read(_DOWN) * (states // shown + 1), _write(_STATE)]
    return "".join(out)
