"""BrainIf that walks a state machine with its line number as the state.

A state is a block of about six lines, whatever the inputs: it steps right,
reads, and jumps by the byte.  A 1 past the last input ends the walk.  The
answer is printed from the last byte, or for a 0 from the last '0' read, or a
climbed one: n=12 two adjacent ones, 1,633 -> 557 chars.

In order, two numbers in halves cost a state a value of the first.  So another
walk reads the first half ahead, by a loop, into every second cell, and the
second half between them as it goes: a shared bit, 8,521 -> 914 chars.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Hashable, Iterator, Mapping

from esolangs.generation.machine import machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.brainif._assembly import _climb, _resolve

type _Moves[S: Hashable] = Mapping[S, tuple[S | None, S | None]]

#: A state, and whether the first half's input, which is held, is next.
type _Held = tuple[int, bool]

#: Off a byte just read, onto a cell that is neither.
_RIGHT = ["if 48 move right", "if 49 move right"]
_LEFT = ["if 48 move left", "if 49 move left"]


def walk(table: str, n: int) -> str | None:
    """Return the shorter walk, or None for a constant or past the state cap."""
    return min(walks(table, n), key=len, default=None)


def walks(table: str, n: int) -> Iterator[str]:
    """Yield the walk in order, then the one with both halves in step."""
    used = essential_inputs(table, n)
    if not used:
        return
    # Leading ignored inputs are moves like any: a cell for them would sit
    # where the walk back looks for a '0'.
    passes = used[-1] + 1
    yield from _in_order(table, n, passes)
    # An odd input has no pair, unless an ignored one follows.
    if passes % 2 and passes < n:
        passes += 1
    if passes % 2 == 0 and passes > 2:
        yield from _in_step(table, n, passes)


def _in_order(table: str, n: int, passes: int) -> Iterator[str]:
    if (found := machine(read_at(table, list(range(passes)), n))) is None:
        return
    moves = dict(enumerate(zip(*found.moves, strict=True)))
    answers = dict(enumerate(found.answers))
    lines = _end_mark(passes)
    lines += _blocks(moves, answers, found.start, lambda _: [*_RIGHT, "if 0 input"])
    back = ["@back", "if 49 move left", "if 49 goto @back"]
    yield _resolve(lines + _shown(table, found.answers, n - passes, [], back))


def _in_step(table: str, n: int, passes: int) -> Iterator[str]:
    half = passes // 2
    order = [at for place in range(half) for at in (place, place + half)]
    if (found := machine(read_at(table, order, n))) is None:
        return
    start = (found.start, True)
    moves: dict[_Held, tuple[_Held | None, _Held | None]] = {}
    queue = [start]
    for state, held in queue:
        if (state, held) in moves:
            continue
        zero, one = (
            None if (to := move[state]) is None else (to, not held)
            for move in found.moves
        )
        moves[state, held] = zero, one
        queue += [at for at in (zero, one) if at is not None]
    answers = {at: found.answers[at[0]] if at[1] else None for at in moves}

    def enter(at: _Held) -> list[str]:
        if not at[1]:
            return [*_RIGHT, "if 0 input"]
        # The next cell holds a byte too, so a 1 is made a 2 to step once.
        lines = ["if 49 increment", "if 48 move right", "if 50 move right"]
        return lines + ["if 0 move right"] * (at == start)

    lines = _end_mark(passes)
    lines += ["@read", "if 0 input", *_RIGHT, "if 0 move right", "if 0 goto @read"]
    lines += ["if 1 move left", "@first", *_LEFT, "if 0 move left"]
    lines += ["if 48 goto @first", "if 49 goto @first", "if 0 move right"]
    lines += _blocks(moves, answers, start, enter)
    back = ["@back", "if 49 move left", "if 50 move left"]
    back += ["if 49 goto @back", "if 50 goto @back"]
    # The second half's last byte is a 0 or a 2, the first half's a 0 or a 1.
    yield _resolve(
        lines + _shown(table, found.answers, n - passes, ["if 50 move left"], back)
    )


def _end_mark(passes: int) -> list[str]:
    """Put a 1 ``passes`` cells right of the pointer."""
    return ["if 0 increment", "if 1 move left", *["if 0 move left"] * (passes - 1)]


def _blocks[S: Hashable](
    moves: _Moves[S],
    answers: Mapping[S, bool | None],
    start: S,
    enter: Callable[[S], list[str]],
) -> list[str]:
    """Return a block a state, each falling into the next where it can.

    ``enter`` steps off the byte that led to the state and onto its own.
    """
    order: dict[S, int] = {}
    waiting: list[S] = [start]
    while waiting:
        state: S | None = waiting.pop()
        while state is not None and state not in order:
            order[state] = len(order)
            new = [to for to in moves[state] if to is not None and to not in order]
            waiting += new[:-1]
            state = new[-1] if new else None
    states = [*order]
    lines = []
    for state, after in zip(states, [*states[1:], None], strict=True):
        lines += [f"@s{order[state]}", *enter(state)]
        if (answer := answers[state]) is not None:
            lines.append(f"if 1 goto @a{int(answer)}")
        zero, one = moves[state]
        for byte, to in ((48, zero), (49, one)):
            if to is not None and to != after:
                lines.append(f"if {byte} goto @s{order[to]}")
    return lines


def _shown(
    table: str,
    answers: Collection[bool | None],
    ignored: int,
    last: list[str],
    back: list[str],
) -> list[str]:
    """Return the lines that print each answer, from the cell holding the 1.

    ``last`` leads from the last byte to a '0' or a '1', and ``back`` from it
    left to a '0', or past the first where every input is 1.
    """
    tail = []
    if ignored:
        # Read past the 1, on the cell to its right, and step back onto it.
        again = ["if 48 increment", "if 49 input"] * (ignored - 1)
        tail += ["if 1 move right", "if 0 input", *again, *_LEFT]
    tail.append("if 1 move left")
    lines = []
    if True in answers:
        lines += ["@a1", *tail, *last, "if 48 increment", "if 49 output"]
        lines.append("if 49 goto @done")
    if False in answers:
        # Only when the all-ones row answers 0 may there be no '0' to find.
        climb = _climb() if table[-1] == "0" else []
        lines += ["@a0", *tail, *back, *climb, "if 48 output"]
    return [*lines, "@done"]
