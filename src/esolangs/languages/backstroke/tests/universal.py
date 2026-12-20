"""One block of Backstroke instructions that runs any program on its tape.

A program is a list of tokens, and token ``t`` works on counter ``t % COUNTERS``.  With
a switch ``J`` and a direction, a token can do these, in this order:

- ``TEST`` changes ``J`` if the counter is 0.
- ``ACT`` adds 1 to the counter if ``J`` is on.  With ``DOWN`` it takes 1 off.
- ``TURN`` changes the direction.  Then the next token that way runs.

The run ends once the counter ``HALT`` is 1 when a token comes to it.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence

from esolangs.languages.backstroke.tests.block_writer import (
    BLANK,
    TRUE,
    Moves,
    spell,
    swap,
)
from tests.support.counter_machine import Machine

#: The counters: the machine's two, its history and a spare one, its state, the
#: transition to the next, what keeps a step from running, whether the run goes
#: back, one that stays 0, whether the run began, and whether it is over.
COUNTERS = 11
_HISTORY, _SPARE, _STATE, _NEXT, _WAIT, _BACK, _NIL, _BEGUN, HALT = range(2, 11)
#: No counter goes below minus this.
_LOW = 40

#: The tracks.  ``_MARK`` has the place in the program and the counters, ``_ZERO`` is
#: where a counter is 0, ``_LAST`` where it ends
#: the run, and ``_FIRST`` where the run starts.
TEST, ACT, DOWN, TURN, _MARK, _ZERO, _LAST, _FIRST = range(8)
TRACKS = 8
type Token = frozenset[int]
type Start = tuple[int, int, int, Sequence[int]]

#: The last places of the block.  They hold the token's flags, ``J`` and its opposite,
#: a blank to work with and three that are for instructions, and those instructions.
_CELLS = ["test", "act", "down", "turn", "J", "not J", "spare", "now"]
_CELLS += ["end", "up 1", "down 1", "on", "back", "edge"]
_FLAGS = dict(zip((TEST, ACT, DOWN, TURN), _CELLS, strict=False))


class _Writer:
    """Write the block.  A run of moves that no cell decides is one instruction.

    A place is a track of the group beside the block, or a name or number in the block.
    """

    def __init__(self, size: int, names: dict[str, int]) -> None:
        self.size, self.names = size, names
        self.code: list[tuple[int, Moves] | None] = []
        self.found: dict[str, int] = {}
        #: The moves for the next instruction, how far they take the block, and
        #: where it runs if not at home.
        self.moves: Moves = {}
        self.shift = 0
        self.at: int | None = None

    def place(self, name: int | str | tuple[int]) -> int:
        if isinstance(name, tuple):
            return self.shift + name[0] - TRACKS
        if isinstance(name, str):
            # The first layouts do not know all names yet.
            name = self.names.setdefault(name, self.size + len(self.names))
        return self.shift + name

    def then(self, moves: Moves) -> None:
        old = self.moves
        moved = {
            new: old.get(moves.get(new, new), moves.get(new, new))
            for new in {*moves, *old}
        }
        self.moves = {new: at for new, at in moved.items() if new != at}

    def swap(self, one: int | str | tuple[int], other: int | str | tuple[int]) -> None:
        self.then(swap(self.place(one), self.place(other)))

    def step(self, groups: int) -> None:
        """Move the block this many groups up the tape, or down if below 0."""
        size, far = self.size, TRACKS * abs(groups)
        block, cells = range(size), range(1, far + 1)
        if groups > 0:
            moves = {at - far: at for at in block} | {size - k: -k for k in cells}
        else:
            moves = {at + far: at for at in block}
            moves |= {k - 1: size + k - 1 for k in cells}
        self.then({self.shift + new: self.shift + at for new, at in moves.items()})
        self.shift += -far if groups > 0 else far

    def carry(self, groups: int) -> None:
        """Take the mark along on a step."""
        here = self.place((_MARK,))
        self.step(groups)
        now = next((new for new, at in self.moves.items() if at == here), here)
        self.then(swap(self.place((_MARK,)), now))

    def emit(self, name: str = "") -> None:
        here = len(self.code)
        self.found[name] = here
        self.code.append((here if self.at is None else self.at, self.moves))
        self.moves, self.shift, self.at = {}, 0, None

    def run(
        self, cell: str | tuple[int], pair: tuple[int | str | tuple[int], ...] = ()
    ) -> None:
        """Run a cell, which swaps the pair if it is true: bring all here and back."""
        here = len(self.code)
        places = [here + 1, here + 3, here + 4]
        new = [self.shift + at for at in places[: 1 + len(pair)]]
        brought = dict(zip(new, map(self.place, (cell, *pair)), strict=True))
        left = sorted(brought.keys() - set(brought.values()))
        free = sorted(set(brought.values()) - brought.keys())
        brought |= dict(zip(free, left, strict=True))
        back = {old - self.shift: at - self.shift for at, old in brought.items()}
        self.then(brought)
        self.emit()
        self.found[f"run {cell}"] = here + 1
        self.code.append(None)
        self.then(back)

    def seek(self, groups: int) -> None:
        """Go from a mark to the next.  It first comes from the left, then by a jump."""
        if self.moves or self.at is not None:
            self.emit()
        start, jump = f"start {groups}", f"jump {groups}"
        self.found[start] = len(self.code)
        self.code.append(None)
        self.swap(start, jump)
        self.run((_MARK,), (start, jump))
        self.step(groups)
        self.run((_MARK,))
        self.code.append(None)
        # The cell swaps the next two, if it is true.  So either the jump runs, or the
        # way out, which puts the two back in order and itself behind the jump.
        here, back = len(self.code), self.moves
        self.swap(start, jump)
        self.emit(jump)
        self.moves, self.at = back, here
        self.swap(here, here + 1)


def _write(size: int, names: dict[str, int]) -> _Writer:
    w = _Writer(size, names)
    # The block is at a counter's mark, with the token's flags in its own cells.
    w.found["again"] = len(w.code)
    w.code.append(None)
    w.swap("again", "round")
    w.run((_FIRST,), ("again", "round"))
    w.run((_LAST,), ("round", "end"))
    w.run("test", ("spare", (_ZERO,)))
    w.run("spare", ("J", "not J"))
    w.run("test", ("spare", (_ZERO,)))
    w.run("act", ("spare", "J"))
    w.run("down", ("up 1", "down 1"))
    w.run("spare", ("now", "up 1"))
    w.run("now")
    w.run("spare", ("now", "up 1"))
    w.run("down", ("up 1", "down 1"))
    w.run("act", ("spare", "J"))
    w.seek(COUNTERS)
    w.run("turn", ("on", "back"))
    for track, name in _FLAGS.items():
        w.swap((track,), name)
    w.run("on")
    for track, name in _FLAGS.items():
        w.swap((track,), name)
    w.seek(-COUNTERS)
    w.emit()
    w.swap("again", "round")
    w.emit("round")
    w.found |= {name: len(w.code) + k for k, name in enumerate(_CELLS)}
    return w


def _layout() -> tuple[_Writer, dict[str, int]]:
    size, names = 0, dict[str, int]()
    while True:
        w = _write(size, names)
        if w.found == names:
            return w, names
        size, names = len(w.code) + len(_CELLS), w.found


def block() -> list[str]:
    """Return the block, which is the same for every program."""
    w, names = _layout()
    code = w.code + [None] * len(_CELLS)
    for name, groups in {
        "up 1": -COUNTERS,
        "down 1": COUNTERS,
        "on": 1,
        "back": -1,
    }.items():
        mover = _Writer(w.size, names)
        mover.carry(groups)
        at = names["run now" if abs(groups) > 1 else "run on"]
        code[names[name]] = at, mover.moves
    # The last jump of the run goes past these cells.
    code[names["end"]] = names["round"], swap(names["round"], names["edge"])
    return [spell(*moves) if moves else BLANK for moves in code]


def _pass_over(cells: list[str], places: range) -> None:
    """Undo a run over the tape's cells, in which each ``TRUE`` swaps two others."""
    for at in reversed(places):
        if cells[at] == TRUE:
            cells[at + 2], cells[at + 3] = cells[at + 3], cells[at + 2]


def load(tokens: Sequence[Token], start: Start, code: list[str]) -> list[str]:
    """Return the tape with the program and its counters, and the block within.

    The start is the first token, the direction, ``J`` and the counters.  The first
    token's counter may never again be what it is then.
    """
    first, way, switch, counts = start
    # Token ``t`` is in group ``t``, and the counters go down from ``_zero()``.
    groups: dict[int, set[int]] = {at: set(flags) for at, flags in enumerate(tokens)}
    groups[first] = {_MARK}
    marks = [
        (track, _zero(counter) - COUNTERS * count)
        for counter, count in enumerate(counts)
        for track, count in ((_MARK, count), (_ZERO, 0))
    ]
    marks.append((_LAST, _zero(HALT) - COUNTERS))
    home = _zero(first) - COUNTERS * counts[first % COUNTERS]
    marks.append((_FIRST, home))
    for track, group in marks:
        groups.setdefault(group, set()).add(track)

    def row(high: int, low: int) -> list[str]:
        return [
            TRUE if track in groups.get(group, ()) else BLANK
            for group in range(high, low - 1, -1)
            for track in range(TRACKS)
        ]

    names, middle = _layout()[1], list(code)
    for flag in tokens[first]:
        middle[names[_FLAGS[flag]]] = TRUE
    middle[names["J" if switch else "not J"]] = TRUE
    if way < 0:
        on, back = names["on"], names["back"]
        middle[on], middle[back] = middle[back], middle[on]
    left = row(len(tokens), home)
    cells = left + middle + row(home - 1, min(groups))
    _pass_over(cells, range(len(left)))
    return cells


def _zero(counter: int) -> int:
    """Return the group of a 0."""
    return counter % COUNTERS - COUNTERS * (_LOW + 1)


def unload(cells: list[str], code: list[str]) -> list[int]:
    """Return the counters on the tape of a halted run."""
    at = cells.index(code[1]) - 1
    cells = cells + [BLANK] * 2 * TRACKS
    end = at + len(code)
    _pass_over(cells, range(end, len(cells) - 4))
    tape = [BLANK] * (-at % TRACKS) + cells[:at] + cells[end:]
    tape += [BLANK] * (-len(tape) % TRACKS)
    assert {*tape} <= {BLANK, TRUE}
    zeros = [k for k, cell in enumerate(tape[_ZERO::TRACKS]) if cell == TRUE]
    top = zeros[0] + _zero(COUNTERS - 1)
    counts = [0] * COUNTERS
    for k, cell in enumerate(tape[_MARK::TRACKS]):
        if cell == TRUE and top - k < 0:
            counter = (top - k) % COUNTERS
            counts[counter] = (_zero(counter) - (top - k)) // COUNTERS
    return counts


def simulate(tokens: Sequence[Token], start: Start, limit: int) -> list[int] | None:
    """Return the counters at the halt, or None if there is none within the limit."""
    at, way, switch, counts = start
    counts = list(counts)
    for _ in range(limit):
        counter, flags = at % COUNTERS, tokens[at]
        over = counter == HALT and counts[counter] == 1
        if TEST in flags:
            switch ^= counts[counter] == 0
        if ACT in flags and switch:
            counts[counter] += -1 if DOWN in flags else 1
        if TURN in flags:
            way = -way
        if over:
            return counts
        at += way
    return None


#: A counter, a value, and whether it has to be that or anything else.
type _Condition = tuple[int, int, bool]
type _Changes = list[tuple[int, int]]
type _Transition = tuple[str, list[_Condition], _Changes, str, list[_Condition]]


def _transitions(machine: Machine) -> list[_Transition]:
    """Return steps of which at most one fits before each configuration, and after it.

    Each has the state it is from, what holds there, what it adds, the state it goes to
    and what holds there.  Where ``k`` ways meet, the history ``h`` becomes ``k h + i``.
    """
    edges: list[tuple[str, list[_Condition], _Changes, int]] = [("start", [], [], 0)]
    for state, (op, arg, *to) in enumerate(machine):
        if op == "inc":
            edges.append((f"{state}", [], [(arg, 1)], to[0]))
        else:
            edges.append((f"{state}", [(arg, 0, False)], [(arg, -1)], to[0]))
            edges.append((f"{state}", [(arg, 0, True)], [], to[1]))
    steps: list[_Transition] = []
    for state in range(len(machine) + 1):
        ways = [edge for edge in edges if edge[3] == state]
        if len(ways) == 1:
            old, holds, adds, _ = ways[0]
            steps.append((old, holds, adds, f"{state}", []))
        if len(ways) < 2:
            continue
        times, move = f"times {state}", f"move {state}"
        steps += [
            (old, holds, [*adds, (_SPARE, nth)], times, [(_SPARE, nth, True)])
            for nth, (old, holds, adds, _) in enumerate(ways)
        ]
        empty, spent = (_HISTORY, 0, True), (_SPARE, 0, True)
        more, left = (_HISTORY, 0, False), (_SPARE, 0, False)
        again = [(_SPARE, nth, False) for nth in range(len(ways))]
        steps += [
            (times, [more], [(_HISTORY, -1), (_SPARE, len(ways))], times, again),
            (times, [empty], [], move, [empty]),
            (move, [left], [(_SPARE, -1), (_HISTORY, 1)], move, [more]),
            (move, [spent], [], f"{state}", []),
        ]
    return steps


class _Program:
    """Tokens that leave ``J`` as it is, with the counter that each is for."""

    def __init__(self) -> None:
        self.tokens: list[Token] = [frozenset()] * _BACK
        self.one(_BACK, TURN, ACT, DOWN)

    def one(self, counter: int, *flags: int) -> None:
        missing = (counter - len(self.tokens)) % COUNTERS
        self.tokens += [frozenset()] * missing + [frozenset(flags)]

    def change(self, counter: int, by: int) -> None:
        for _ in range(abs(by)):
            self.one(counter, *([ACT] if by > 0 else [ACT, DOWN]))

    def add(self, counter: int, by: int) -> None:
        if by:
            self.one(_NIL, TEST)
            self.change(counter, by)
            self.one(_NIL, TEST)

    def wait(self, by: int, condition: _Condition) -> None:
        """Add ``by`` to what keeps a step from running, unless the condition holds."""
        counter, value, same = condition
        self.add(counter, -value)
        tests = [_NIL, counter] if same else [counter]
        for tested in tests:
            self.one(tested, TEST)
        self.change(_WAIT, by)
        for tested in reversed(tests):
            self.one(tested, TEST)
        self.add(counter, value)

    def when(self, conditions: Iterable[_Condition], changes: _Changes) -> None:
        """Change counters that no condition is on."""
        conditions = list(conditions)
        for condition in conditions:
            self.wait(1, condition)
        self.one(_WAIT, TEST)
        for counter, by in changes:
            self.change(counter, by)
        self.one(_WAIT, TEST)
        for condition in conditions:
            self.wait(-1, condition)


def compile_machine(
    machine: Machine, counts: tuple[int, int]
) -> tuple[list[Token], Start]:
    """Return tokens that do one step each time they run forward, and nothing back.

    A step puts its number on ``_NEXT`` by the state, then changes counters and state by
    the number, and then takes the number off by the new state.
    """
    steps = _transitions(machine)
    states = list(dict.fromkeys(step[end] for step in steps for end in (0, 3)))
    assert len(states) <= _LOW
    assert len(steps) <= _LOW
    program = _Program()
    program.one(_NIL, TEST)
    program.wait(1, (_BACK, 0, True))
    program.when([(_STATE, 0, True)], [(_BEGUN, 1)])
    first = max(
        at
        for at, flags in enumerate(program.tokens)
        if flags == {ACT} and at % COUNTERS == _BEGUN
    )

    def by_state(
        way: int, conditions: Callable[[_Transition], list[_Condition]]
    ) -> None:
        for state in states:
            program.wait(1, (_STATE, 0, True))
            for nth, step in enumerate(steps, 1):
                if step[0 if way > 0 else 3] == state:
                    program.when(conditions(step), [(_NEXT, way * nth)])
            program.wait(-1, (_STATE, 0, True))
            program.add(_STATE, -1)
        program.add(_STATE, len(states))

    by_state(1, lambda step: step[1])
    for old, _, changes, new, _ in steps:
        program.add(_NEXT, -1)
        by = states.index(new) - states.index(old)
        program.when([(_NEXT, 0, True)], [*changes, (_STATE, by)])
    program.add(_NEXT, len(steps))
    by_state(-1, lambda step: step[4])
    over = f"{len(machine)}"
    if over in states:
        program.when([(_STATE, states.index(over), True)], [(HALT, 1)])
    program.wait(-1, (_BACK, 0, True))
    program.one(_NIL, TEST)
    program.one(_BACK, TURN, ACT)
    return program.tokens, (first, 1, 1, [*counts, *[0] * (COUNTERS - 2)])
