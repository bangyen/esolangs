"""A walk of a small state machine: one wire holds each state's answer.

The machine reads the inputs last to first.  A wire starts with every state's
answer at the end of its walk, one bit a state, and each port, first to last,
calls one step function on it: a state's new bit is the old bit of the state it
moves to, chosen by the input.  After the last port the start's bit is the
table's.  States with one answer whatever follows need no bit: a choice with
one is an AND or an OR.
"""

from __future__ import annotations

from functools import cache
from itertools import groupby
from typing import TYPE_CHECKING

from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import read_at
from esolangs.languages.circuit_diagram.generator.counted import (
    Drawn,
    _Canvas,
    _staircase,
)
from esolangs.languages.circuit_diagram.generator.folded_table import _define, _names
from esolangs.languages.circuit_diagram.generator.summed import _pick

if TYPE_CHECKING:
    from collections.abc import Sequence

#: Most states a walk may have.
_STATES = 12
#: Moves to a state that answers 0, or 1, whatever follows.
_NEVER, _ALWAYS = -1, -2

#: A choice of its input rows 1 and 3 by the row below: ``~x AND``, ``~x OR``, both.
_CHOICES = {
    "zero": ("---.", "    a-:", "-~-."),
    "one": ("-~-.", "    o-:", "---."),
    "both": ("----.", "     a--.", "-.-~.    o-:", "  .---. /", "       a", "------."),
}


def walked(table: str, used: Sequence[int], ports: int) -> Drawn | None:
    """Draw the walk of a table over the ``used`` ports, if few states answer it."""
    backwards = read_at(table, [*range(len(used))][::-1], len(used))
    if (found := machine(backwards, _STATES)) is None:
        return None
    settled = _settled(found)
    live = [state for state in range(len(found.answers)) if state not in settled]
    order = live[::-1]
    if found.start in settled or len(order) < 2:
        return None
    bits = settled | {state: bit for bit, state in enumerate(order)}
    choices = []
    for state in order:
        zero, one = (moves[state] for moves in found.moves)
        # A move no row makes copies the other.
        arms = [arm for arm in (zero, one) if arm is not None]
        choices.append((bits[arms[0]], bits[arms[-1]]))
    # A step's rows join its new wire in the order they print, a gate later than
    # a copy and each split later than the last, so that has to be the states'.
    ready = [
        max(_depth(arm, len(order)) for arm in arms) + (arms[0] != arms[1])
        for arms in choices
    ]
    if ready != sorted(ready) or any(max(arms) < 0 for arms in choices):
        return None

    names = _names()
    kinds = {kind for arms in choices if (kind := _kind(*arms)) in _CHOICES}
    gates = {"and": "a", "or": "o"} | {kind: next(names) for kind in sorted(kinds)}
    lines = [
        line for kind in sorted(kinds) for line in _define(gates[kind], *_CHOICES[kind])
    ]
    step, answers, start = next(names), next(names), next(names)
    lines += _step(step, choices, gates)
    runs = [
        ("()"[answer], len([*run]))
        for answer, run in groupby(bool(found.answers[state]) for state in order)
    ]
    source = "".join([runs[0][0], _label(runs[0][1])])
    if len(runs) > 1:
        first = "--:" if runs[0][1] == 1 else _label(runs[0][1]) + ":"
        lines += _define(answers, first, *(c + _label(k) + ":" for c, k in runs[1:]))
        source += answers + "-"
    lines += _pick(start, len(order), bits[found.start], negated=False)
    return Drawn(_staircase(lines, source, [step] * len(used), start, used, ports)[1])


def _label(width: int) -> str:
    """Return a wire of ``width`` bits."""
    return "-" if width == 1 else f"-{width}-"


def _settled(found: Machine) -> dict[int, int]:
    """Return the states with one answer whatever follows, and that answer."""
    settled: dict[int, int] = {}
    for answer, name in ((False, _NEVER), (True, _ALWAYS)):
        states = {s for s, a in enumerate(found.answers) if a in (answer, None)}
        while left := {
            s for s in states if {m[s] for m in found.moves} - {None} - states
        }:
            states -= left
        settled = dict.fromkeys(states, name) | settled
    return settled


def _depth(bit: int, size: int) -> int:
    """Return how many splits reach ``bit`` of a wire of ``size``."""
    if bit < 0 or size == 1:
        return 0
    half = size // 2
    return 1 + (_depth(bit, half) if bit < half else _depth(bit - half, size - half))


def _kind(zero: int, one: int) -> str:
    """Name the gate choosing between two bits by an input."""
    if zero == one:
        return "copy"
    if zero < 0:
        return "and" if zero == _NEVER else "one"
    if one < 0:
        return "or" if one == _ALWAYS else "zero"
    return "both"


def _step(
    name: str, choices: Sequence[tuple[int, int]], gates: dict[str, str]
) -> list[str]:
    """Define the step: each output bit is one of two input bits.

    The wire splits down to a bit every third row, and a bit runs up and down a
    column to the choices that read it.  Output ``i`` leaves row ``3i + 1``, its
    choices' arms above and below; the input climbs its own column from the
    bottom row.
    """
    canvas = _Canvas()
    across: set[tuple[int, int]] = set()
    down: set[tuple[int, int]] = set()
    corners: set[tuple[int, int]] = set()

    def run(row: int, start: int, stop: int) -> None:
        across.update((row, col) for col in range(start, stop))

    def climb(rows: set[int], col: int) -> None:
        down.update((row, col) for row in range(min(rows), max(rows) + 1))
        corners.update((row, col) for row in rows)

    leaves = _fan(canvas, len(choices))
    # The rows each bit is read on.
    rows: dict[int, set[int]] = {}
    for out, arms in enumerate(choices):
        for arm, row in zip(arms, (3 * out, 3 * out + 2), strict=True):
            if arm >= 0 and (row % 3 == 0 or arms[0] != arms[1]):
                rows.setdefault(arm, {3 * arm + 1}).add(row)
    # Bits whose spans stay a row apart share a column.
    base = max(leaves) + 2
    columns: list[list[tuple[int, int]]] = []
    at: dict[int, int] = {}
    for bit in sorted(rows):
        low, high = min(rows[bit]), max(rows[bit])
        free = (
            index
            for index, spans in enumerate(columns)
            if all(high + 1 < start or stop + 1 < low for start, stop in spans)
        )
        if (index := next(free, len(columns))) == len(columns):
            columns.append([])
        columns[index].append((low, high))
        at[bit] = base + 2 * index
        run(3 * bit + 1, leaves[bit] + 1, at[bit])
        climb(rows[bit], at[bit])
    bus = base + 2 * len(columns) + 1
    chosen = set()
    for out, (zero, one) in enumerate(choices):
        row = 3 * out + 1
        # Neighbouring gates stand apart, or their corners would join.
        gate = bus + 3 + 2 * (out % 2)
        if zero == one:
            run(row - 1, at[zero] + 1, gate + 3)
            canvas.put(row - 1, gate + 3, ":")
            continue
        chosen.add(row)
        run(row, bus + 1, gate)
        for arm, side in ((zero, row - 1), (one, row + 1)):
            if arm >= 0:
                run(side, at[arm] + 1, gate - 1)
                corners.add((side, gate - 1))
        canvas.put(row, gate, gates[_kind(zero, one)] + "-:")
    bottom = 3 * len(choices)
    run(bottom, 0, bus)
    climb(chosen | {bottom}, bus)
    for row, col in across | down:
        if canvas.cells.get((row, col), "-") == "-":
            crossed = (row, col) in across and (row, col) in down
            canvas.put(row, col, "=" if crossed else "-|"[(row, col) in down])
    for row, col in corners:
        canvas.put(row, col, ".")
    return _define(name, *canvas.lines())


def _fan(canvas: _Canvas, size: int) -> list[int]:
    """Split the wire down to its bits, bit ``i`` on row ``3i + 1``; their columns."""
    leaves = [0] * size

    @cache
    def middle(low: int, high: int) -> int:
        """Return the row the bits ``low`` to ``high`` split on."""
        if high - low == 1:
            return 3 * low + 1
        half = low + (high - low) // 2
        return (middle(low, half) + middle(half, high)) // 2

    def split(low: int, high: int, col: int) -> None:
        if high - low == 1:
            leaves[low] = col
            return
        row, half = middle(low, high), low + (high - low) // 2
        feed = ("." if col else "") + f"-{high - low}-<"
        canvas.put(row, col, feed)
        col += len(feed)
        for part, step in (((low, half), -1), ((half, high), 1)):
            to = middle(*part)
            for between in range(row + step, to, step):
                canvas.put(between, col, "|")
            canvas.put(row + step, col, ".")
            canvas.put(to, col, ".")
            split(*part, col)

    split(0, size, 0)
    return leaves
