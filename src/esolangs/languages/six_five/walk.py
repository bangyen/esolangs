"""Run a state machine over the inputs in one loop.

Cell 0 holds the state, cell 1 the read, cell 2 five a pass left.  A case is
``7j`` over a jump to the next one, then the step to the new state; a move
that stays has none.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.generation.machine import machine


def _add(value: int) -> str:
    """The fewest of ``5``/``6``/``2``/``9`` adding ``value``."""
    fives, sixes = min(
        ((a, (value - 5 * a) // 6) for a in range(-7, 8) if (value - 5 * a) % 6 == 0),
        key=lambda pair: abs(pair[0]) + abs(pair[1]),
    )
    return ("5" * fives or "2" * -fives) + ("6" * sixes or "9" * -sixes)


def _ordered(moves: Sequence[int | None]) -> list[tuple[int, int]]:
    """The moves that leave their state, a move before any that would undo it."""
    left = {j: t for j, t in enumerate(moves) if t is not None and t != j}
    out = []
    while left:
        # A target that is still to be tested goes first; a cycle starts anywhere.
        j = next((j for j, t in left.items() if t not in left), next(iter(left)))
        out.append((j, left.pop(j)))
    return out


def walked(table: str, n: int, most: int, label: str) -> str:
    """Return the walk of ``table``, or ``""`` past ``most`` markers.

    ``label`` spells an operand by its index.  States past 35 have no ``7n``.
    """
    if (found := machine(table, most + 1)) is None:
        return ""
    sections = [_ordered(found.moves[bit]) for bit in (0, 1)]
    ones = [j for j, answer in enumerate(found.answers) if answer]
    top, end = object(), object()
    other = object()
    parts: list[object] = ["1" + "5" * n, top, "3B992", ("7V8", other), "3"]
    for bit, cases in enumerate(sections):
        if bit:
            parts += [other, "3"]
        for at, (j, to) in enumerate(cases):
            after = object() if at < len(cases) - 1 else end
            parts += [(f"7{label[j]}8", after), _add(to - j)]
            # Only a later case can take the new state for its own.
            if any(to == later for later, _ in cases[at + 1 :]):
                parts.append(("8", end))
            if after is not end:
                parts.append(after)
        if not bit:
            # A read 1 still has to step back to the state.
            parts.append(("8", end))
    parts += [end, "1270", ("8", top), "33"]
    for j in ones:
        after = object()
        parts += [(f"7{label[j]}8", after), "11" + _print(1) + "0", after]
    parts.append("11" + _print(0))
    return _numbered(parts, most, label)


def _numbered(parts: Sequence[object], most: int, label: str) -> str:
    """Spell the markers and the jumps to them, or ``""`` past ``most`` markers."""
    marks = [part for part in parts if type(part) is object]
    if len(marks) > most:
        return ""
    number = {mark: label[i + 1] for i, mark in enumerate(marks)}
    out = []
    for part in parts:
        if isinstance(part, str):
            out.append(part)
        elif isinstance(part, tuple):
            out.append(part[0] + number[part[1]])
        else:
            out.append("4")
    return "".join(out)


def _print(bit: int) -> str:
    """Raise a blank cell to ``0`` or ``1`` and print it."""
    return _add(48 + bit) + "A"
