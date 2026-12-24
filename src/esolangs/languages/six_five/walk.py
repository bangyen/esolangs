"""Run a state machine over the inputs in one loop.

Cell 0 holds the state, cell 1 the read, cell 2 five a pass left.  A case is
``7j`` over a jump to the next one, then the step to the new state; a move
that stays has none.

:func:`paired` holds the inputs on the tape first, to walk two numbers' bits in
step: the p-th bit it walks is at cell 2p, and each pass leaves the state in
the blank cell before the next.  Past the last bit the cell is zero, which a
stored bit never is.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Sequence

from esolangs.generation.machine import Machine, machine, machines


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
    zeros = [j for j, answer in enumerate(found.answers) if not answer]
    hit = int(len(ones) <= len(zeros))
    tested = ones if hit else zeros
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
    for j in tested:
        after = object()
        parts += [(f"7{label[j]}8", after), "11" + _print(hit), after]
    parts.append("11" + _print(1 - hit))
    return _numbered(parts, most, label)


def paired(table: str, n: int, most: int, label: str) -> Iterator[str]:
    """Yield the walks of ``table`` that hold the inputs, within ``most`` markers."""
    for order, found in machines(table, n, most):
        if code := _numbered([*_held(order), *_loop(found, label)], most, label):
            yield code


def _held(order: Sequence[int]) -> Iterator[object]:
    """Store each input at twice its place in ``order`` and go back to cell 0."""
    cells = [2 * order.index(i) for i in range(len(order))]
    at = 0
    for i, cell in enumerate(cells):
        # Going left past cells stored four apart, a loop finds the blank one.
        if i > 2 and cell < at - 12 and at - cells[i - 2] == 4:
            blank = at % 4 - 4
            yield from _left(4)
            yield _moved(cell - blank)
        else:
            yield _moved(cell - at)
        yield "B"
        at = cell
    if at == max(cells) > 12:
        yield from _left(2)
        yield "1"
    else:
        yield _moved(-at)


def _moved(cells: int) -> str:
    """Move the pointer: ``1`` is two right and ``3`` one left."""
    return "3" * -cells if cells < 0 else "1" * ((cells + 1) // 2) + "3" * (cells % 2)


def _left(step: int) -> list[object]:
    """Go left ``step`` cells at a time to a blank one."""
    top = object()
    return [top, "3" * step, "70", ("8", top)]


def _loop(found: Machine, label: str) -> Iterator[object]:
    """Yield the loop over the stored bits, from the first, and the answers."""
    uses = Counter(to for half in found.moves for to in half if to is not None)
    states = range(len(found.answers))
    # The start is the blank cell's; the state most moves write is spelled shortest.
    used = sorted(states, key=lambda state: (state != found.start, -uses[state]))
    spelled = sorted(range(len(label)), key=lambda value: (len(_add(value)), value))
    code = dict(zip(used, spelled, strict=False))
    top, one, end = object(), object(), object()
    yield from (top, "992", ("7V8", one))
    for bit, moves in enumerate(found.moves):
        if bit:
            yield one
        yield "3"
        targets = Counter(to for to in moves if to is not None)
        rest = targets.most_common(1)[0][0] if targets else found.start
        for state, to in enumerate(moves):
            if to not in {None, rest}:
                after = object()
                yield (f"7{label[code[state]]}8", after)
                yield "1" + _add(code[to])
                yield from (("8", end), after)
        yield "1" + _add(code[rest])
        if not bit:
            yield ("8", end)
    yield from (end, "1370", ("8", top), "3")
    ones = [state for state in states if found.answers[state]]
    zeros = [state for state in states if found.answers[state] is False]
    hit = int(len(ones) <= len(zeros))
    for state in ones if hit else zeros:
        after = object()
        yield from ((f"7{label[code[state]]}8", after), "11" + _print(hit) + "0", after)
    yield "11" + _print(1 - hit)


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
    return _add(48 + bit) + "A0"
