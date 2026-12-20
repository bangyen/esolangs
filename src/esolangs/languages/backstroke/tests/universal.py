"""One block of Backstroke instructions that runs any program on its tape.

The program is a list of tokens ``(kind, counter)`` on ``COUNTERS`` counters.  ``inc``
and ``dec`` change one.  The brackets come in pairs on one counter and can be undone:

- ``( )`` runs its body until the counter is 0, which it has to be at the start.
- ``{ }`` runs its body if the counter is not 0, and then it must not be 0 after it.
- ``[ ]`` runs its body if the counter is 0, and then it must be 0 after it.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from esolangs.languages.backstroke.tests.block_writer import (
    BLANK,
    TRUE,
    Jump,
    Writer,
    spell_block,
    swap,
)
from tests.support.counter_machine import Machine

COUNTERS = 6
type Token = tuple[str, int | None]

#: The tracks: a flag for each thing a token can say, the counters, the counter in
#: use, the place in the program and how deep the brackets are.
_FLAGS = ["halt", "test", "more", "inc", "dec", "open", "close"]
_PICK = len(_FLAGS)
_COUNT = _PICK + COUNTERS
_USED = _COUNT + COUNTERS
_PLACE, _DEPTH, TRACKS = _USED + 1, _USED + 2, _USED + 3
#: The flags of each kind.  ``more`` is for a jump on a counter that is not 0.
_KINDS = {
    "halt": ["halt"],
    "nop": [],
    "inc": ["inc"],
    "dec": ["dec"],
    "(": ["test", "more", "open"],
    ")": ["test", "more", "close"],
    "{": ["test", "open"],
    "}": ["test", "close"],
    "[": ["test", "more", "open"],
    "]": ["test", "more", "close"],
}
CLOSING = {"(": ")", "{": "}", "[": "]"}
#: The place of the cell that says whether to jump, from the block's end.
_JUMPS = -3


class _Writer(Writer):
    """The block is at the token's group, and ``away`` from it at group 0."""

    def away(self, body: Callable[[], None]) -> None:
        self.seek(_PLACE, -1)
        body()
        self.seek(_PLACE, 1)

    def when(self, flag: int, body: Callable[[], None]) -> None:
        blank, true = self.branch(flag)
        self.land(true)
        body()
        done = self.jump()
        self.land(blank)
        self.join(flag, self.jump(), done)

    def flip(self, track: int) -> None:
        """Change whether to jump if the cell is true."""
        self.choose(track, lambda: (self.here - 4, self.here - 3))

    def rename(self, old: int, new: int) -> None:
        self.seek(old, 1)
        self.emit(lambda: swap(old - TRACKS, new - TRACKS))
        self.seek(new, -1)

    def test(self) -> None:
        self.step(1)
        self.flip(_USED)
        self.step(-1)

    def scan(self, way: int) -> None:
        """Go to the bracket that this one is paired with."""
        up, down = ("open", "close")[::way]
        self.seek(_PLACE, -1)
        self.step(1)
        again, first = Jump(), self.jump()
        self.join(_DEPTH, again, first)
        self.step(-1)
        self.seek(_PLACE, 1)
        self.when(_FLAGS.index(up), lambda: self.away(lambda: self.add(_DEPTH, 1)))
        self.when(_FLAGS.index(down), lambda: self.away(lambda: self.add(_DEPTH, -1)))
        self.seek(_PLACE, -1)
        self.step(1)
        blank, true = self.branch(_DEPTH)
        self.land(blank)
        self.step(-1)
        self.add(_PLACE, way)
        self.step(1)
        self.jump(again)
        self.land(true)
        self.step(-1)
        self.seek(_PLACE, 1)


def block() -> list[str]:
    """Return the block, which is the same for every program."""
    w = _Writer(TRACKS)
    flag = _FLAGS.index
    w.emit()
    w.step(1)
    again, first = Jump(), w.jump()
    w.join(_PLACE, again, first)
    w.step(-1)
    w.seek(_PLACE, 1)
    blank, stop = w.branch(flag("halt"))
    w.land(blank)
    for k in range(COUNTERS):
        w.when(_PICK + k, lambda k=k: w.away(lambda: w.rename(_COUNT + k, _USED)))
    w.when(flag("test"), lambda: w.away(w.test))
    w.flip(flag("more"))
    w.when(flag("inc"), lambda: w.away(lambda: w.add(_USED, 1)))
    w.when(flag("dec"), lambda: w.away(lambda: w.add(_USED, -1)))
    for k in range(COUNTERS):
        w.when(_PICK + k, lambda k=k: w.away(lambda: w.rename(_USED, _COUNT + k)))
    stay, go = w.branch(_JUMPS)
    w.land(go)
    right, left = w.branch(flag("close"))
    w.land(left)
    w.scan(-1)
    back = w.jump()
    w.land(right)
    w.scan(1)
    w.join(flag("close"), back, w.jump())
    gone = w.jump()
    w.land(stay)
    w.away(lambda: w.add(_PLACE, 1))
    w.join(_JUMPS, w.jump(), gone)
    w.seek(_PLACE, -1)
    w.step(1)
    w.jump(again)
    # Whether to jump, as two cells of which one is true; a bracket's test swaps
    # them.  Then the cell a test uses, and where a halted run arrives.
    for _ in range(4):
        w.emit()
    stop.to = w.here - 1
    cells = spell_block(w)
    cells[-4] = TRUE
    return cells


def _pass_over(cells: list[str], places: range) -> None:
    """Undo a run over the tape's cells, in which each ``TRUE`` swaps two others."""
    for at in reversed(places):
        if cells[at] == TRUE:
            cells[at + 2], cells[at + 3] = cells[at + 3], cells[at + 2]


def load(tokens: Sequence[Token], counts: Sequence[int], code: list[str]) -> list[str]:
    """Return the tape with the program and its counters, and the block after it."""
    size = max(len(tokens), max(counts) + 1) + 2
    groups = [[BLANK] * TRACKS for _ in range(size)]
    for track in range(_COUNT, TRACKS):
        groups[0][track] = TRUE
    for track, count in enumerate(counts, _COUNT):
        groups[1 + count][track] = TRUE
    groups[1][_PLACE] = groups[1][_DEPTH] = TRUE
    for group, (kind, counter) in zip(groups[1:], tokens, strict=False):
        for name in _KINDS[kind]:
            group[_FLAGS.index(name)] = TRUE
        if counter is not None:
            group[_PICK + counter] = TRUE
    tape = [cell for group in reversed(groups) for cell in group]
    cells = tape + code
    _pass_over(cells, range(len(tape)))
    return cells


def unload(cells: list[str], code: list[str]) -> list[int]:
    """Return the counters on the tape of a halted run."""

    def start(row: list[str]) -> int:
        return next(at for at, cell in enumerate(row) if cell not in (TRUE, BLANK))

    at = start(cells) - start(code)
    cells = [BLANK] * max(0, -at) + cells + [BLANK] * (3 + TRACKS)
    at = max(0, at)
    end = at + len(code)
    _pass_over(cells, range(end, len(cells) - 3))
    tape = cells[:at] + cells[end : len(cells) - (len(cells) - end) % TRACKS]
    tape = [BLANK] * (-len(tape) % TRACKS) + tape
    counts = []
    for track in range(_COUNT, _USED):
        row = tape[track::TRACKS][::-1]
        home, mark = (group for group, cell in enumerate(row) if cell == TRUE)
        counts.append(mark - home - 1)
    return counts


def simulate(
    tokens: Sequence[Token], counts: Sequence[int], limit: int
) -> list[int] | None:
    """Return the counters at the halt, or None if a bracket or ``dec`` is misused."""
    counts = list(counts)
    pair: dict[int, int] = {}
    stack: list[int] = []
    for at, (kind, _) in enumerate(tokens):
        if kind in CLOSING:
            stack.append(at)
        elif kind in CLOSING.values():
            pair[at] = stack.pop()
            pair[pair[at]] = at
    at = 0
    for _ in range(limit):
        kind, counter = tokens[at]
        if kind == "halt":
            return counts
        if counter is not None:
            zero = counts[counter] == 0
            if kind == "inc":
                counts[counter] += 1
            elif kind == "dec":
                if zero:
                    return None
                counts[counter] -= 1
            else:
                jump = zero == (kind in "{}")
                # These are only reached by a jump if the counter says so.
                if jump and kind in "(]}":
                    return None
                if jump:
                    at = pair[at]
        at += 1
    return None


#: What ``compile_tokens`` has on the counters: the machine's two, its state, the
#: edge to the next one, the history and a counter for the loops.
_STATE, _EDGE, _HISTORY, _LOOP = 2, 3, 4, 5


def _change(counter: int, by: int) -> list[Token]:
    return [("inc" if by > 0 else "dec", counter)] * abs(by)


def _wrap(bracket: str, counter: int, body: list[Token]) -> list[Token]:
    return [(bracket, counter), *body, (CLOSING[bracket], counter)]


def _cases(counter: int, cases: list[list[Token]]) -> list[Token]:
    """Run the case that the counter gives, which must not change it."""
    tokens = _wrap("[", counter, cases[0])
    if len(cases) > 1:
        rest = _cases(counter, cases[1:])
        tokens += _wrap(
            "{", counter, [*_change(counter, -1), *rest, *_change(counter, 1)]
        )
    return tokens


def _from(counter: int, least: int, body: list[Token]) -> list[Token]:
    """Run the body if the counter is ``least`` or more."""
    for _ in range(least):
        body = _wrap("{", counter, [*_change(counter, -1), *body, *_change(counter, 1)])
    return body


def _drain(source: int, into: int, by: int, least: int) -> list[Token]:
    """Add ``by`` to ``into`` for each 1 in ``source``; it starts below ``least``.

    The loop counter is 1 at the end of a round if another one follows.  Its start
    takes that 1 off again, by whether ``into`` is below ``least``.  One more round
    sees to it that there is a first one.
    """
    body = [
        *_from(into, least, _change(_LOOP, -1)),
        *_change(source, -1),
        *_change(into, by),
        *_wrap("{", source, _change(_LOOP, 1)),
    ]
    return [*_change(source, 1), *_wrap("(", _LOOP, body), *_change(into, -by)]


def compile_tokens(machine: Machine) -> list[Token]:
    """Return tokens that run the machine on counters 0 and 1.

    The state is 0 before the start and at the halt, and else 1 more than the
    machine's.  Edges are numbered by where they go.  The history takes a digit for
    which of the ways into its state each step took.
    """
    halt = len(machine)

    def number(state: int) -> int:
        return 0 if state == halt else state + 1

    #: The state it goes to, the one it is from, the counter and how that changes.
    edges = [(number(0), 0, 0, 0)]
    for state, (op, counter, *targets) in enumerate(machine, 1):
        changes = [1] if op == "inc" else [-1, 0]
        edges += [
            (number(to), state, counter, change)
            for to, change in zip(targets, changes, strict=True)
        ]
    edges.sort()
    states = range(halt + 1)
    ways = [sum(edge[0] == state for edge in edges) for state in states]
    first = [sum(ways[:state]) for state in states]
    choose = []
    for state in states:
        mine = {edge[3]: at for at, edge in enumerate(edges) if edge[1] == state}
        if len(mine) == 1:
            choose.append(_change(_EDGE, *mine.values()))
        else:
            counter = machine[state - 1][1]
            choose.append(
                _wrap("{", counter, _change(_EDGE, mine[-1]))
                + _wrap("[", counter, _change(_EDGE, mine[0]))
            )
    follow = [
        _change(_STATE, to - state) + _change(counter, change)
        for to, state, counter, change in edges
    ]
    step = [
        *_cases(_STATE, choose),
        *_cases(_EDGE, follow),
        *_cases(_STATE, [_change(_EDGE, -at) for at in first]),
    ]
    if max(ways) > 1:
        step += _drain(_HISTORY, _EDGE, max(ways), max(ways))
        step += _drain(_EDGE, _HISTORY, 1, 1)
    return [("nop", None), *_wrap("(", _STATE, step), ("halt", None)]
